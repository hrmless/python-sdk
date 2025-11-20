#!/usr/bin/env python3
"""
HRMLESS API Examples
====================

This script demonstrates how to use the HRMLESS API client to manage positions, 
candidates, and interviews programmatically.

The HRMLess client handles all authentication, token refresh, and retries automatically!

Requirements:
    - Set USERNAME and PASSWORD environment variables (or use examples.env)
    - Install required packages: requests

Usage:
    source examples.env
    python examples.py

API Documentation: https://docs.hrmless.com
"""

import os
import sys
import json
from typing import Optional
from modules.hrmless import HRMLess, AuthenticationError, APIError

# Color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(text):
    """Print a formatted section header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 80}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(80)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 80}{Colors.ENDC}\n")

def print_success(text):
    """Print success message"""
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_error(text):
    """Print error message"""
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def print_info(text):
    """Print info message"""
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")

def print_json(data, label=None):
    """Pretty print JSON data"""
    if label:
        print(f"{Colors.OKBLUE}{label}:{Colors.ENDC}")
    print(json.dumps(data, indent=2))

def check_env_variables():
    """Verify required environment variables are set"""
    print_header("Checking Environment Variables")
    
    required_vars = ['USERNAME', 'PASSWORD']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print_error(f"Missing environment variables: {', '.join(missing_vars)}")
        print_info("Please set them or source the examples.env file:")
        print_info("  source examples.env")
        return False
    
    print_success("All required environment variables are set")
    return True

def example_authentication() -> Optional[HRMLess]:
    """
    Example: Authentication
    
    The HRMLess client automatically:
    - Authenticates on instantiation
    - Refreshes tokens in background
    - Retries failed requests with new tokens
    
    Returns:
        HRMLess: Authenticated client instance or None
    """
    print_header("Authentication")
    
    try:
        # Initialize client (automatically authenticates)
        client = HRMLess()
        
        print_success("Successfully authenticated with HRMLESS API")
        print_info(f"User ID: {client.user_id}")
        
        # Display user's organizations
        if client.orgs:
            print_info("Organizations:")
            for org in client.orgs:
                print(f"  - {org.get('name', 'Unknown')} (ID: {org.get('id', 'Unknown')})")
        else:
            print_error("No organizations found for this user")
            return None
        
        return client
        
    except AuthenticationError as e:
        print_error(f"Authentication failed: {e}")
        return None
    except Exception as e:
        print_error(f"Unexpected error during authentication: {e}")
        return None

def example_organization_settings(client: HRMLess, org_id: str) -> None:
    """
    Example: Get and Update Organization Settings
    
    API Endpoint: GET/PUT /org/{org_id}/settings/
    
    This demonstrates how to retrieve and update organization settings.
    """
    print_header("Organization Settings")
    
    try:
        # Get current organization settings
        print_info("Fetching organization settings...")
        settings = client.get_org_settings(org_id)
        
        print_success("Retrieved organization settings")
        print_json(settings, "Current Settings")
        
        # Example: Update organization settings (commented out to prevent modifications)
        print_info("\nExample: Updating organization settings...")
        print_info("(Commented out to prevent modifications)")
        print("""
        updated = client.update_org_settings(org_id, {
            "organization_name": "Updated Company Name",
            "contact_email": "newemail@company.com"
        })
        if updated:
            print_success("Organization settings updated")
            print_json(updated, "Updated Settings")
        """)
        
    except APIError as e:
        print_error(f"API error: {e}")
    except Exception as e:
        print_error(f"Unexpected error: {e}")

def example_positions(client: HRMLess, org_id: str) -> Optional[str]:
    """
    Example: Position Management (CRUD Operations)
    
    API Endpoints:
    - GET    /org/{org_id}/position              - List all positions
    - POST   /org/{org_id}/position              - Create position
    - GET    /org/{org_id}/position/{position_id} - Get position by ID
    - PUT    /org/{org_id}/position/{position_id} - Update position
    - DELETE /org/{org_id}/position/{position_id} - Delete position
    
    This demonstrates complete position lifecycle management.
    """
    print_header("Position Management")
    
    try:
        # 1. List all positions
        print_info("Fetching all positions...")
        positions = client.get_positions(org_id)
        
        print_success(f"Retrieved {len(positions)} position(s)")
        if positions:
            print_json(positions[0], "Sample Positions (first 1)")
        else:
            print_info("No positions found")
        
        # 2. Create a new position (example - commented out)
        print_info("\nExample: Creating a new position...")
        print_info("(Commented out to prevent test data creation)")
        print("""
        new_position = client.create_position(org_id, {
            "name": "Senior Software Engineer",
            "description": "Looking for an experienced software engineer...",
            "department": "Engineering",
            "location": "Remote",
            "employment_type": "Full-time",
            "language": "en"
        })
        print_success(f"Created position: {new_position['name']}")
        """)
        
        # 3. Get specific position by ID (if positions exist)
        if positions:
            position_id = positions[0].get('id')
            print_info(f"\nFetching position by ID: {position_id}...")
            position = client.get_position_by_id(org_id, position_id)
            
            print_success("Retrieved position details")
            print_json(position, "Position Details")
            
            # 4. Update position (example - commented out)
            print_info("\nExample: Updating position...")
            print_info("(Commented out to prevent modifications)")
            print("""
            updated = client.update_position(org_id, position_id, {
                "description": "Updated job description",
                "status": "active"
            })
            print_success("Position updated")
            """)
            
            return position_id
        
        return None
        
    except APIError as e:
        print_error(f"API error: {e}")
        return None
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return None

def example_candidates(client: HRMLess, org_id: str, position_id: Optional[str]) -> Optional[str]:
    """
    Example: Candidate Management (CRUD Operations)
    
    API Endpoints:
    - GET    /org/{org_id}/positions/{position_id}/                            - List candidates
    - POST   /org/{org_id}/positions/{position_id}/                            - Add candidate
    - GET    /org/{org_id}/positions/{position_id}/candidates/{candidate_id}/  - Get candidate
    - PUT    /org/{org_id}/positions/{position_id}/candidates/{candidate_id}/  - Update candidate
    - DELETE /org/{org_id}/positions/{position_id}/candidates/{candidate_id}/  - Delete candidate
    
    This demonstrates complete candidate lifecycle management.
    """
    print_header("Candidate Management")
    
    if not position_id:
        print_error("No position ID available. Skipping candidate examples.")
        return None
    
    try:
        # 1. List all candidates for a position
        print_info(f"Fetching candidates for position {position_id}...")
        candidates = client.get_candidates(org_id, position_id)
        
        print_success(f"Retrieved {len(candidates)} candidate(s)")
        if len(candidates) > 0:
            print_json(candidates[0], "Sample Candidates (first 1)")
        else:
            print_info("No candidates found for this position")
        
        # 2. Create a new candidate (example - commented out)
        print_info("\nExample: Adding a new candidate...")
        print_info("(Commented out to prevent test data creation)")
        print("""
        new_candidate = client.create_candidate(org_id, position_id, {
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "phone": "+1234567890",
            "resume_url": "https://example.com/resume.pdf",
            "status": "new"
        })
        print_success(f"Created candidate: {new_candidate['first_name']} {new_candidate['last_name']}")
        """)
        
        # 3. Get specific candidate by ID (if candidates exist)
        if len(candidates) > 0:
            candidate_id = candidates[0].get('id')
            print_info(f"\nFetching candidate by ID: {candidate_id}...")
            candidate = client.get_candidate_by_id(org_id, position_id, candidate_id)
            
            print_success("Retrieved candidate details")
            print_json(candidate, "Candidate Details")
            
            # 4. Update candidate (example - commented out)
            print_info("\nExample: Updating candidate status...")
            print_info("(Commented out to prevent modifications)")
            print("""
            updated = client.update_candidate(
                org_id, position_id, candidate_id,
                {"status": "screening", "notes": "Completed initial phone screen"},
                pop_null=True
            )
            print_success("Candidate updated")
            """)
            
            return candidate_id
        
        return None
        
    except APIError as e:
        print_error(f"API error: {e}")
        return None
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        return None

def example_interviews(client: HRMLess, org_id: str, position_id: Optional[str], candidate_id: Optional[str]) -> None:
    """
    Example: Interview Management
    
    API Endpoint:
    - GET /org/{org_id}/positions/{position_id}/candidates/{candidate_id}/interview/
    - PUT /org/{org_id}/positions/{position_id}/candidates/{candidate_id}/interview/
    
    This demonstrates how to retrieve and manage candidate interviews.
    """
    print_header("Interview Management")
    
    if not candidate_id:
        print_error("No candidate ID available. Skipping interview examples.")
        return
    
    try:
        # 1. Get interview details for a candidate
        print_info(f"Fetching interview details for candidate {candidate_id}...")
        interview = client.get_interview(org_id, position_id, candidate_id)
        
        print_success("Retrieved interview details")
        print_json(interview, "Interview Details")
        
        # The interview response typically includes:
        # - interview_link: URL for the candidate to take the interview
        # - status: Interview status (pending, completed, etc.)
        # - questions: List of interview questions
        # - responses: Candidate's responses (if completed)
        # - score: Interview score/assessment
        
        # 2. Update interview (example - commented out)
        print_info("\nExample: Updating interview settings...")
        print_info("(Commented out to prevent modifications)")
        print("""
        updated = client.update_interview(
            org_id, position_id, candidate_id,
            {
                "status": "scheduled",
                "scheduled_time": "2025-11-20T10:00:00Z",
                "notes": "Technical interview scheduled"
            },
            pop_null=True
        )
        print_success("Interview updated")
        """)
        
    except APIError as e:
        print_error(f"API error: {e}")
        print_info("This may be normal if no interview has been created yet")
    except Exception as e:
        print_error(f"Unexpected error: {e}")

def main() -> None:
    """
    Main function to run all HRMLESS API examples
    
    This demonstrates the complete workflow:
    1. Environment setup and authentication
    2. Organization settings management
    3. Position CRUD operations
    4. Candidate CRUD operations
    5. Interview management
    
    The HRMLess client handles all authentication and token refresh automatically!
    """
    print(f"{Colors.BOLD}{Colors.HEADER}")
    print("""
    ╔═══════════════════════════════════════════════════════════════════════╗
    ║                                                                       ║
    ║                    HRMLESS API Examples                               ║
    ║                                                                       ║
    ║  This script demonstrates the HRMLESS API functionality              ║
    ║  with automatic authentication and token management.                 ║
    ║                                                                       ║
    ╚═══════════════════════════════════════════════════════════════════════╝
    """)
    print(f"{Colors.ENDC}")
    
    # Step 1: Check environment
    if not check_env_variables():
        sys.exit(1)
    
    # Step 2: Initialize client (authenticates automatically)
    client: Optional[HRMLess] = example_authentication()
    if not client:
        print_error("\nAuthentication failed. Please check your credentials.")
        sys.exit(1)
    
    # Step 3: Get organization ID
    try:
        print_header("Getting Organization ID")
        org_id = client.get_org_id()
        print_success(f"Organization ID: {org_id}")
    except APIError as e:
        print_error(f"Failed to get organization ID: {e}")
        sys.exit(1)
    
    # Step 4: Run examples
    try:
        # Organization Settings
        example_organization_settings(client, org_id)
        
        # Position Management
        position_id = example_positions(client, org_id)
        
        # Candidate Management
        candidate_id = example_candidates(client, org_id, position_id)
        
        # Interview Management
        example_interviews(client, org_id, position_id, candidate_id)
        
        # Summary
        print_header("Examples Complete")
        print_success("All API examples have been demonstrated successfully!")
        print_info("\nKey Features:")
        print_info("  • Automatic authentication and token refresh")
        print_info("  • Automatic retry on token expiration (401 errors)")
        print_info("  • Simple, clean API - no manual token management needed")
        print_info("\nNote: Most write operations are commented out to prevent")
        print_info("creating test data. Uncomment them to test creation/updates.")
        print_info("\nFor full API documentation, visit: https://docs.hrmless.com")
        
    except KeyboardInterrupt:
        print_error("\n\nExecution interrupted by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
