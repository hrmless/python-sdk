# HRMLESS API Examples

This repository contains example code for interacting with the HRMLESS API using Python.

## Overview

HRMLESS provides a comprehensive API for managing:
- **Organizations**: Settings and configuration
- **Positions**: Job postings and requirements
- **Candidates**: Applicant information and tracking
- **Interviews**: Automated interview scheduling and management
- **Integrations**: Third-party system connections

## Prerequisites

- Python 3.7+
- `requests` library
- HRMLESS account credentials

## Installation

1. Clone this repository:
```bash
git clone https://github.com/hrmless/public-examples.git
cd public-examples
```

2. Install required dependencies:
```bash
pip install requests
```

3. Set up your credentials:
```bash
cp examples.env .env
# Edit .env with your credentials
source .env
```

## Configuration

Set the following environment variables:

```bash
export USERNAME="your_hrmless_username"
export PASSWORD="your_hrmless_password"
```

Alternatively, edit `examples.env` and source it:
```bash
source examples.env
```

## Usage

Run the complete example script:

```bash
python examples.py
```

This will demonstrate:
1. **Authentication** - Automatic OIDC authentication with token refresh
2. **Organization Settings** - Get and update organization configuration
3. **Position Management** - Create, read, update, delete positions
4. **Candidate Management** - Add and manage candidates
5. **Interview Management** - Schedule and track interviews

**The client automatically handles:**
- Authentication on initialization
- Token refresh in the background
- Automatic retry on 401 errors
- Thread-safe token management

## Module Structure

### `modules/hrmless.py`

A unified Python client that handles both API requests and authentication automatically.

**Main Class: `HRMLess`**

The client automatically:
- Authenticates when initialized
- Refreshes tokens before they expire (background thread)
- Retries failed requests with fresh tokens
- Is thread-safe for concurrent use

**Example:**
```python
from modules.hrmless import HRMLess

# Initialize client (automatically authenticates)
client = HRMLess()  # Uses USERNAME and PASSWORD from env

# Or pass credentials directly
client = HRMLess(username="your_username", password="your_password")

# Now use the client - authentication is handled automatically!
org_id = client.get_org_id()
positions = client.get_positions(org_id)
```

**Context Manager Support:**
```python
with HRMLess() as client:
    org_id = client.get_org_id()
    positions = client.get_positions(org_id)
# Cleanup happens automatically
```

## API Methods

All methods automatically handle authentication and token refresh. No need to pass tokens!

### Organization
## API Methods

All methods automatically handle authentication and token refresh. No need to pass tokens!

### Organization

```python
# Get organization ID
org_id = client.get_org_id()

# Get organization settings
settings = client.get_org_settings(org_id)

# Update organization settings
updated = client.update_org_settings(org_id, {
    "organization_name": "New Name"
})
```

### Position Management

```python
# List all positions
positions = client.get_positions(org_id)

# Get position by ID
position = client.get_position_by_id(org_id, position_id)

# Create position
new_position = client.create_position(org_id, {
    "name": "Software Engineer",
    "description": "Job description here",
    "department": "Engineering",
    "location": "Remote",
    "employment_type": "Full-time",
    "language": "en"
})

# Update position
updated = client.update_position(org_id, position_id, {
    "status": "active"
})

# Delete position
client.delete_position(org_id, position_id)
```

### Candidate Management

```python
# List candidates for a position
response = client.get_candidates(org_id, position_id)
candidates = response['items']

# Get candidate by ID
candidate = client.get_candidate_by_id(org_id, position_id, candidate_id)

# Add candidate
new_candidate = client.create_candidate(org_id, position_id, {
    "first_name": "John",
    "last_name": "Doe",
    "email": "john@example.com",
    "phone": "+1234567890"
})

# Update candidate
updated = client.update_candidate(org_id, position_id, candidate_id, {
    "status": "screening"
}, pop_null=True)

# Delete candidate
client.delete_candidate(org_id, position_id, candidate_id)
```

### Interview Management

```python
# Get interview details
interview = client.get_interview(org_id, position_id, candidate_id)

# Update interview
updated = client.update_interview(org_id, position_id, candidate_id, {
    "status": "scheduled",
    "scheduled_time": "2025-11-20T10:00:00Z"
}, pop_null=True)
```

## Error Handling

The client automatically handles token expiration and retries. For other errors, catch `APIError`:

```python
from modules.hrmless import HRMLess, APIError, AuthenticationError

try:
    client = HRMLess()
    positions = client.get_positions(org_id)
except AuthenticationError as e:
    print(f"Authentication failed: {e}")
except APIError as e:
    print(f"API error: {e}")
    print(f"Status code: {e.status_code}")
```

Common HTTP status codes:
- **200**: Success
- **401**: Unauthorized - Automatically handled by retry
- **403**: Forbidden - Insufficient permissions
- **404**: Not Found - Resource doesn't exist
- **422**: Validation Error - Invalid request data

## API Response Examples

### Authentication Response
```json
{
  "access_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9...",
  "expires_in": 300,
  "refresh_expires_in": 1800,
  "token_type": "Bearer"
}
```

### Position Response
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Senior Software Engineer",
  "description": "We are looking for an experienced software engineer...",
  "department": "Engineering",
  "location": "Remote",
  "employment_type": "Full-time",
  "language": "en",
  "status": "active",
  "created_at": "2025-11-19T10:00:00Z",
  "updated_at": "2025-11-19T10:00:00Z"
}
```

### Candidate Response
```json
{
  "id": "650e8400-e29b-41d4-a716-446655440001",
  "first_name": "John",
  "last_name": "Doe",
  "email": "john.doe@example.com",
  "phone": "+1234567890",
  "status": "new",
  "resume_url": "https://example.com/resume.pdf",
  "created_at": "2025-11-19T10:00:00Z",
  "updated_at": "2025-11-19T10:00:00Z"
}
```

### Interview Response
```json
{
  "id": "750e8400-e29b-41d4-a716-446655440002",
  "interview_link": "https://interview.hrmless.com/abc123",
  "status": "pending",
  "questions": [
    {
      "id": "q1",
      "question": "Tell me about yourself",
      "type": "open-ended"
    }
  ],
  "scheduled_time": null,
  "completed_at": null,
  "score": null
}
```

## Best Practices

1. **Initialize Once**: Create one client instance and reuse it throughout your application
2. **Context Managers**: Use `with` statement for automatic cleanup
3. **Error Handling**: Catch `APIError` and `AuthenticationError` for graceful error handling
4. **Data Validation**: Validate data before sending to avoid 422 errors
5. **Logging**: Enable logging to debug issues:
   ```python
   import logging
   logging.basicConfig(level=logging.INFO)
   ```

## Example Workflows

### Complete Hiring Workflow

```python
from modules.hrmless import HRMLess

# Initialize client once
client = HRMLess()
org_id = client.get_org_id()

# 1. Create a position
position = client.create_position(org_id, {
    "name": "Software Engineer",
    "description": "Full stack developer position",
    "department": "Engineering",
    "location": "Remote",
    "employment_type": "Full-time",
    "language": "en"
})
position_id = position['id']

# 2. Add candidate
candidate = client.create_candidate(org_id, position_id, {
    "first_name": "Jane",
    "last_name": "Smith",
    "email": "jane@example.com",
    "phone": "+1234567890"
})
candidate_id = candidate['id']

# 3. Get interview link
interview = client.get_interview(org_id, position_id, candidate_id)
print(f"Send this link to candidate: {interview['interview_link']}")

# 4. Update candidate status
client.update_candidate(org_id, position_id, candidate_id, {
    "status": "interview_sent"
})
```

### Bulk Import Candidates

```python
import csv
from modules.hrmless import HRMLess

client = HRMLess()
org_id = client.get_org_id()
position_id = "your-position-id"

with open('candidates.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        try:
            candidate = client.create_candidate(org_id, position_id, {
                "first_name": row['first_name'],
                "last_name": row['last_name'],
                "email": row['email'],
                "phone": row['phone']
            })
            print(f"✓ Added: {candidate['first_name']} {candidate['last_name']}")
        except Exception as e:
            print(f"✗ Failed to add {row['email']}: {e}")
```

## Documentation

- **API Documentation**: https://docs.hrmless.com
- **API Reference**: https://docs.hrmless.com/api
- **Support**: contactus@hrmless.com

## License

This project is licensed under the terms specified at https://www.hrmless.com/terms-conditions

## Contributing

This is a public example repository. For issues or suggestions, please contact HRMLESS support.

## Support

For questions or issues:
- Email: contactus@hrmless.com
- Documentation: https://docs.hrmless.com
- Terms: https://www.hrmless.com/terms-conditions
