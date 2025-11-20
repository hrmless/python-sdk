"""
HRMLESS API Client
==================

A Python client for the HRMLESS API with automatic authentication and token management.

Example usage:
    from modules.hrmless import HRMLess
    
    # Initialize client (automatically authenticates)
    client = HRMLess()  # Uses USERNAME and PASSWORD from env
    
    # Or pass credentials directly
    client = HRMLess(username="your_username", password="your_password")
    
    # Get organization ID
    org_id = client.get_org_id()
    
    # List positions
    positions = client.get_positions(org_id)
    
    # Create a candidate
    candidate = client.create_candidate(org_id, position_id, {
        "first_name": "John",
        "last_name": "Doe",
        "email": "john@example.com"
    })
"""

import requests
import json
import os
import base64
import logging
import threading
import time
import atexit
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any

logger = logging.getLogger(__name__)


class HRMLessError(Exception):
    """Base exception for HRMLess API errors"""
    pass


class AuthenticationError(HRMLessError):
    """Raised when authentication fails"""
    pass


class APIError(HRMLessError):
    """Raised when API request fails"""
    def __init__(self, message: str, status_code: Optional[int] = None, response: Optional[str] = None):
        self.status_code = status_code
        self.response = response
        super().__init__(message)


class HRMLess:
    """
    HRMLESS API Client
    
    This class provides a simple interface to the HRMLESS API with automatic
    authentication and token management.
    
    Args:
        username: HRMLESS username (defaults to USERNAME env var)
        password: HRMLESS password (defaults to PASSWORD env var)
        api_url: Base API URL (defaults to production)
        oidc_url: OIDC authentication URL (defaults to production)
        auto_retry: Automatically retry on token expiration (default: True)
        
    Example:
        >>> client = HRMLess()
        >>> org_id = client.get_org_id()
        >>> positions = client.get_positions(org_id)
    """
    
    def __init__(
        self, 
        username: Optional[str] = None,
        password: Optional[str] = None,
        api_url: str = "https://api-nervai.hrmless.com/api/v1",
        oidc_url: str = "https://login.hrmless.com",
        auto_retry: bool = True
    ):
        self.username = username or os.environ.get("USERNAME")
        self.password = password or os.environ.get("PASSWORD")
        self.api_url = api_url
        self.oidc_url = oidc_url
        self.auto_retry = auto_retry
        
        # Authentication state
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.token_expires_at: Optional[datetime] = None
        self.refresh_token_expires_at: Optional[datetime] = None
        self.user_id: Optional[str] = None
        self.orgs: List[Dict] = []
        
        # Thread safety
        self._lock = threading.Lock()
        self._refresh_thread: Optional[threading.Thread] = None
        self._shutdown_event = threading.Event()
        self._refresh_in_progress = False
        self._last_refresh_attempt: Optional[datetime] = None
        
        # Validate credentials
        if not self.username or not self.password:
            raise AuthenticationError(
                "Username and password are required. "
                "Set USERNAME and PASSWORD environment variables or pass them to the constructor."
            )
        
        # Authenticate on initialization
        self._authenticate()
        
        # Start background token refresh
        self._start_token_refresh_thread()
        
        # Register cleanup on exit
        atexit.register(self._cleanup)
    
    def __enter__(self):
        """Context manager support"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Cleanup on context manager exit"""
        self._cleanup()
        return False
    
    # =========================================================================
    # Authentication Methods (Private)
    # =========================================================================
    
    def _authenticate(self) -> bool:
        """Authenticate with OIDC and obtain tokens"""
        if self._refresh_in_progress:
            logger.debug("Refresh already in progress, waiting...")
            time.sleep(1)
            return True
        
        with self._lock:
            self._refresh_in_progress = True
            try:
                # Rate limit refresh attempts
                if self._last_refresh_attempt:
                    time_since_last = (datetime.now() - self._last_refresh_attempt).total_seconds()
                    if time_since_last < 5:
                        logger.debug(f"Skipping refresh, last attempt was {time_since_last:.1f}s ago")
                        return True
                
                self._last_refresh_attempt = datetime.now()
                
                # Determine if we need fresh login
                need_fresh_login = (
                    not self.access_token or 
                    not self.refresh_token or
                    (self.refresh_token_expires_at and 
                     datetime.now() >= self.refresh_token_expires_at - timedelta(minutes=5))
                )
                
                if need_fresh_login:
                    logger.info("Performing fresh login...")
                    response = self._login()
                else:
                    logger.info("Refreshing access token...")
                    response = self._refresh_access_token()
                
                # Fallback to fresh login if refresh fails
                if not response:
                    logger.warning("Token refresh failed, attempting fresh login...")
                    self.access_token = None
                    self.refresh_token = None
                    response = self._login()
                    if not response:
                        raise AuthenticationError("Authentication failed")
                
                # Update tokens
                self.access_token = response.get("access_token")
                self.refresh_token = response.get("refresh_token")
                
                # Parse JWT and extract info
                parsed_token = self._parse_jwt(self.access_token)
                if not parsed_token:
                    raise AuthenticationError("Failed to parse JWT token")
                
                # Set expiration times
                exp_timestamp = parsed_token.get("exp")
                if exp_timestamp:
                    self.token_expires_at = datetime.fromtimestamp(exp_timestamp)
                    logger.info(f"Access token expires at {self.token_expires_at}")
                else:
                    self.token_expires_at = datetime.now() + timedelta(minutes=5)
                    logger.warning("No exp claim in JWT, using 5-minute fallback")
                
                if response.get("refresh_expires_in"):
                    self.refresh_token_expires_at = datetime.now() + timedelta(
                        seconds=response.get("refresh_expires_in")
                    )
                
                # Extract user info
                self.user_id = parsed_token.get("sub")
                
                # Get organizations (only on initial login)
                if not self.orgs:
                    self.orgs = self._get_users_orgs()
                    if not self.orgs:
                        logger.warning("User is not assigned to any organizations")
                
                logger.info("Authentication successful")
                return True
                
            except Exception as e:
                logger.error(f"Authentication failed: {e}")
                raise AuthenticationError(f"Authentication failed: {e}")
            finally:
                self._refresh_in_progress = False
    
    def _login(self) -> Optional[Dict]:
        """Perform OIDC login"""
        try:
            url = f"{self.oidc_url}/realms/nervai/protocol/openid-connect/token"
            response = requests.post(
                url,
                data={
                    "grant_type": "password",
                    "client_id": "nervai_no_consent_frontend",
                    "username": self.username,
                    "password": self.password
                },
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Login failed: {e}")
            return None
    
    def _refresh_access_token(self) -> Optional[Dict]:
        """Refresh the access token using refresh token"""
        try:
            url = f"{self.oidc_url}/realms/nervai/protocol/openid-connect/token"
            response = requests.post(
                url,
                data={
                    "grant_type": "refresh_token",
                    "client_id": "nervai_no_consent_frontend",
                    "refresh_token": self.refresh_token
                },
                timeout=30
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Token refresh failed: {e}")
            return None
    
    def _parse_jwt(self, token: str) -> Optional[Dict]:
        """Parse JWT token and extract payload"""
        try:
            header, payload, signature = token.split(".")
            decoded_payload = json.loads(base64.urlsafe_b64decode(payload + "=="))
            return decoded_payload
        except Exception as e:
            logger.error(f"Failed to parse JWT: {e}")
            return None
    
    def _get_users_orgs(self) -> List[Dict]:
        """Get organizations for the authenticated user"""
        try:
            # Make a request to get org_id which returns user's organizations
            url = f"{self.api_url}/org_id"
            headers = {"Authorization": f"Bearer {self.access_token}"}
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            # Return organizations if available
            org_id = data.get("org_id")
            if org_id:
                return [{"id": org_id, "name": "Organization"}]
            return []
        except Exception as e:
            logger.error(f"Failed to get user organizations: {e}")
            return []
    
    def _token_expired(self) -> bool:
        """Check if token is expired or close to expiring"""
        if not self.token_expires_at:
            return True
        return datetime.now() >= self.token_expires_at - timedelta(minutes=1)
    
    def _start_token_refresh_thread(self):
        """Start background thread for automatic token refresh"""
        if self._refresh_thread is None or not self._refresh_thread.is_alive():
            self._refresh_thread = threading.Thread(
                target=self._token_refresh_worker, 
                daemon=True
            )
            self._refresh_thread.start()
            logger.debug("Token refresh background thread started")
    
    def _token_refresh_worker(self):
        """Background worker that automatically refreshes tokens"""
        logger.debug("Token refresh worker started")
        while not self._shutdown_event.is_set():
            try:
                if self.token_expires_at:
                    refresh_time = self.token_expires_at - timedelta(minutes=2)
                    now = datetime.now()
                    
                    if now >= refresh_time:
                        logger.info("Token refresh needed (background)")
                        try:
                            self._authenticate()
                            logger.info("Token refreshed successfully (background)")
                        except Exception as e:
                            logger.error(f"Background token refresh failed: {e}")
                    
                    if not self._shutdown_event.wait(10):
                        continue
                else:
                    if not self._shutdown_event.wait(10):
                        continue
            except Exception as e:
                logger.error(f"Error in token refresh worker: {e}")
                if not self._shutdown_event.wait(10):
                    continue
    
    def _cleanup(self):
        """Cleanup on exit"""
        self._shutdown_event.set()
        if self._refresh_thread and self._refresh_thread.is_alive():
            self._refresh_thread.join(timeout=5)
    
    # =========================================================================
    # HTTP Request Methods (Private)
    # =========================================================================
    
    def _request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None,
        params: Optional[Dict] = None,
        retry_on_401: bool = True
    ) -> Any:
        """
        Make an API request with automatic token refresh on 401
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint (without base URL)
            data: JSON data for request body
            params: Query parameters
            retry_on_401: Retry once if 401 error occurs
            
        Returns:
            Response data (JSON parsed)
            
        Raises:
            APIError: If request fails
        """
        # Check if token needs refresh
        if self._token_expired():
            logger.info("Token expired, refreshing before request...")
            self._authenticate()
        
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.request(
                method,
                url,
                headers=headers,
                json=data,
                params=params,
                timeout=30
            )
            
            # Handle 401 (token expired) - retry once
            if response.status_code == 401 and retry_on_401 and self.auto_retry:
                logger.warning("Received 401, refreshing token and retrying...")
                self._authenticate()
                # Update header with new token
                headers["Authorization"] = f"Bearer {self.access_token}"
                # Retry with new token (but don't retry again to avoid infinite loop)
                response = requests.request(
                    method,
                    url,
                    headers=headers,
                    json=data,
                    params=params,
                    timeout=30
                )
            
            response.raise_for_status()
            
            # Return JSON if available, otherwise return True for success
            try:
                return response.json()
            except ValueError:
                return True
                
        except requests.HTTPError as e:
            error_msg = f"API request failed: {method} {endpoint} - {e}"
            try:
                error_detail = response.json()
                error_msg += f"\nDetails: {json.dumps(error_detail, indent=2)}"
            except:
                error_msg += f"\nResponse: {response.text}"
            
            raise APIError(error_msg, status_code=response.status_code, response=response.text)
        except requests.RequestException as e:
            raise APIError(f"Network error: {e}")
    
    # =========================================================================
    # Public API Methods - Organization
    # =========================================================================
    
    def get_org_id(self) -> str:
        """
        Get the organization ID for API calls

        Docs:
            https://docs.hrmless.com/api/organization?lang=python#get-org-id
        
        Returns:
            str: Organization ID
            
        Raises:
            APIError: If request fails or no organizations found
            
        Example:
            >>> client = HRMLess()
            >>> org_id = client.get_org_id()
        """
        response = self._request("GET", "/org_id")
        org_id = response.get('org_id')
        if not org_id:
            raise APIError("No organization ID found for user")
        return org_id
    
    def get_org_settings(self, org_id: str) -> Dict:
        """
        Get organization settings

        Docs:
            https://docs.hrmless.com/api/organization?lang=python#get-org-settings
        
        Args:
            org_id: Organization ID
            
        Returns:
            dict: Organization settings
            
        Example:
            >>> settings = client.get_org_settings(org_id)
            >>> print(settings['organization_name'])
        """
        response = self._request("GET", f"/org/{org_id}/settings/")
        return response.get('org', {})
    
    def update_org_settings(self, org_id: str, settings: Dict) -> Dict:
        """
        Update organization settings

        Docs:
            https://docs.hrmless.com/api/organization?lang=python#update-org-settings
        
        Args:
            org_id: Organization ID
            settings: Dictionary of settings to update
            
        Returns:
            dict: Updated organization settings
            
        Example:
            >>> client.update_org_settings(org_id, {
            ...     "organization_name": "New Name",
            ...     "default_language": "en"
            ... })
        """
        return self._request("PUT", f"/org/{org_id}/settings/", data=settings)
    
    # =========================================================================
    # Public API Methods - Positions
    # =========================================================================
    
    def get_positions(self, org_id: str) -> List[Dict]:
        """
        Get all positions for an organization

        Docs: 
            https://docs.hrmless.com/api/position?lang=python#get-all-positions
        
        Args:
            org_id: Organization ID
            
        Returns:
            list: List of position dictionaries
            
        Example:
            >>> positions = client.get_positions(org_id)
            >>> for position in positions:
            ...     print(position['name'])
        """
        response = self._request("GET", f"/org/{org_id}/position")
        return response.get('items', [])
    
    def get_position_by_id(self, org_id: str, position_id: str) -> Dict:
        """
        Get a specific position by ID

        Docs:
            https://docs.hrmless.com/api/position?lang=python#get-position-by-id
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            
        Returns:
            dict: Position details
            
        Example:
            >>> position = client.get_position_by_id(org_id, position_id)
            >>> print(position['name'])
        """
        return self._request("GET", f"/org/{org_id}/position/{position_id}")
    
    def create_position(self, org_id: str, data: Dict) -> Dict:
        """
        Create a new position
        
        Docs: 
            https://docs.hrmless.com/api/position?lang=python#create-position
        
        Args:
            org_id: Organization ID
            data: Position data (name, description, department, etc.)
            
        Returns:
            dict: Created position details
            
        Example:
            >>> position = client.create_position(org_id, {
            ...     "name": "Software Engineer",
            ...     "description": "Full stack developer",
            ...     "department": "Engineering",
            ...     "location": "Remote",
            ...     "employment_type": "Full-time",
            ...     "language": "en"
            ... })
        """
        return self._request("POST", f"/org/{org_id}/position", data=data)
    
    def update_position(self, org_id: str, position_id: str, data: Dict) -> Dict:
        """
        Update an existing position

        Docs: 
            https://docs.hrmless.com/api/position?lang=python#update-position-by-id
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            data: Position data to update
            
        Returns:
            dict: Updated position details
            
        Example:
            >>> client.update_position(org_id, position_id, {
            ...     "status": "active",
            ...     "description": "Updated description"
            ... })
        """
        return self._request("PUT", f"/org/{org_id}/position/{position_id}", data=data)
    
    def delete_position(self, org_id: str, position_id: str) -> bool:
        """
        Delete a position

        Docs: 
            https://docs.hrmless.com/api/position?lang=python#delete-position-by-id
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            
        Returns:
            bool: True if successful
            
        Example:
            >>> client.delete_position(org_id, position_id)
        """
        return self._request("DELETE", f"/org/{org_id}/position/{position_id}")
    
    # =========================================================================
    # Public API Methods - Candidates
    # =========================================================================
    
    def get_candidates(self, org_id: str, position_id: str) -> Dict:
        """
        Get all candidates for a position

        Docs: 
            https://docs.hrmless.com/api/candidates?lang=python#get-candidates
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            
        Returns:
            dict: Response with 'items' containing list of candidates
            
        Example:
            >>> response = client.get_candidates(org_id, position_id)
            >>> candidates = response['items']
            >>> for candidate in candidates:
            ...     print(f"{candidate['first_name']} {candidate['last_name']}")
        """
        return self._request("GET", f"/org/{org_id}/positions/{position_id}")
    
    def get_candidate_by_id(
        self, 
        org_id: str, 
        position_id: str, 
        candidate_id: str
    ) -> Dict:
        """
        Get a specific candidate by ID

        Docs: 
            https://docs.hrmless.com/api/candidates?lang=python#get-candidate-by-id
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            candidate_id: Candidate ID
            
        Returns:
            dict: Candidate details
            
        Example:
            >>> candidate = client.get_candidate_by_id(org_id, position_id, candidate_id)
            >>> print(candidate['email'])
        """
        return self._request(
            "GET", 
            f"/org/{org_id}/positions/{position_id}/candidates/{candidate_id}"
        )
    
    def create_candidate(
        self, 
        org_id: str, 
        position_id: str, 
        data: Dict
    ) -> Dict:
        """
        Add a new candidate to a position

        Docs: 
            https://docs.hrmless.com/api/candidates?lang=python#add-candidates
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            data: Candidate data (first_name, last_name, email, etc.)
            
        Returns:
            dict: Created candidate details
            
        Example:
            >>> candidate = client.create_candidate(org_id, position_id, {
            ...     "first_name": "John",
            ...     "last_name": "Doe",
            ...     "email": "john@example.com",
            ...     "phone": "+1234567890",
            ...     "status": "new"
            ... })
        """
        return self._request("POST", f"/org/{org_id}/positions/{position_id}/", data=data)
    
    def update_candidate(
        self, 
        org_id: str, 
        position_id: str, 
        candidate_id: str,
        data: Dict,
        pop_null: bool = True
    ) -> Dict:
        """
        Update a candidate

        Docs: 
            https://docs.hrmless.com/api/candidates?lang=python#update-candidates
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            candidate_id: Candidate ID
            data: Candidate data to update
            pop_null: Remove None values from data before sending (default: True)
            
        Returns:
            dict: Updated candidate details
            
        Example:
            >>> client.update_candidate(org_id, position_id, candidate_id, {
            ...     "status": "screening",
            ...     "notes": "Completed phone screen"
            ... })
        """
        if pop_null:
            data = {k: v for k, v in data.items() if v is not None}
        
        return self._request(
            "PUT",
            f"/org/{org_id}/positions/{position_id}/candidates/{candidate_id}/",
            data=data
        )
    
    def delete_candidate(
        self, 
        org_id: str, 
        position_id: str, 
        candidate_id: str
    ) -> bool:
        """
        Delete a candidate

        Docs:
            https://docs.hrmless.com/api/candidates?lang=python#delete-candidate-by-id
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            candidate_id: Candidate ID
            
        Returns:
            bool: True if successful
            
        Example:
            >>> client.delete_candidate(org_id, position_id, candidate_id)
        """
        return self._request(
            "DELETE",
            f"/org/{org_id}/positions/{position_id}/candidates/{candidate_id}/"
        )
    
    # =========================================================================
    # Public API Methods - Interviews
    # =========================================================================
    
    def get_interview(
        self, 
        org_id: str, 
        position_id: str, 
        candidate_id: str
    ) -> Dict:
        """
        Get interview details for a candidate

        Docs: 
            https://docs.hrmless.com/api/candidates?lang=python#get-candidate-interview
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            candidate_id: Candidate ID
            
        Returns:
            dict: Interview details including interview_link, status, questions
            
        Example:
            >>> interview = client.get_interview(org_id, position_id, candidate_id)
            >>> print(f"Interview link: {interview['interview_link']}")
            >>> print(f"Status: {interview['status']}")
        """
        return self._request(
            "GET",
            f"/org/{org_id}/positions/{position_id}/candidates/{candidate_id}/interview"
        )
    
    def update_interview(
        self,
        org_id: str,
        position_id: str,
        candidate_id: str,
        data: Dict,
        pop_null: bool = True
    ) -> Dict:
        """
        Update interview details

        Docs: 
            https://docs.hrmless.com/api/candidates?lang=python#get-candidate-interview
        
        Args:
            org_id: Organization ID
            position_id: Position ID
            candidate_id: Candidate ID
            data: Interview data to update
            pop_null: Remove None values from data before sending (default: True)
            
        Returns:
            dict: Updated interview details
            
        Example:
            >>> client.update_interview(org_id, position_id, candidate_id, {
            ...     "status": "scheduled",
            ...     "scheduled_time": "2025-11-20T10:00:00Z"
            ... })
        """
        if pop_null:
            data = {k: v for k, v in data.items() if v is not None}
        
        return self._request(
            "PUT",
            f"/org/{org_id}/positions/{position_id}/candidates/{candidate_id}/interview/",
            data=data
        )
    
    def get_token(self) -> str:
        """
        Get the current access token (for advanced use cases)
        
        Returns:
            str: Current access token
            
        Note:
            Most users won't need this as authentication is handled automatically
        """
        if self._token_expired():
            self._authenticate()
        return self.access_token


# Convenience function for backward compatibility
def get_client(username: Optional[str] = None, password: Optional[str] = None) -> HRMLess:
    """
    Create and return an HRMLess client instance
    
    Args:
        username: HRMLESS username (defaults to USERNAME env var)
        password: HRMLESS password (defaults to PASSWORD env var)
        
    Returns:
        HRMLess: Authenticated client instance
        
    Example:
        >>> from modules.hrmless import get_client
        >>> client = get_client()
        >>> org_id = client.get_org_id()
    """
    return HRMLess(username=username, password=password)

