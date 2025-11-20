# HRMLESS API Examples

This repository contains example code for interacting with the HRMLESS API using Python.

official user documentation: https://docs.hrmless.com/developer/scripts_apis/examples
## Overview

HRMLESS provides a comprehensive API for managing:
- **Organizations**: Settings and configuration
- **Positions**: Job postings and requirements
- **Candidates**: Applicant information and tracking
- **Interviews**: Automated interview scheduling and management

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

## Available Actions and API Docs
| type | action | docs url |
|---|---|---|  
| GET | client.get_org_id | [get-org-id](https://docs.hrmless.com/api/organization?lang=python#get-org-id) |
| GET | client.get_org_settings  | [get-org-settings](https://docs.hrmless.com/api/organization?lang=python#get-org-settings)  |
| PUT | client.update_org_settings  | [update-org-settings](https://docs.hrmless.com/api/organization?lang=python#update-org-settings) |
| GET | client.get_positions | [get-all-positions](https://docs.hrmless.com/api/position?lang=python#get-all-positions)  |
| GET | client.get_position_by_id | [get-position-by-id](https://docs.hrmless.com/api/position?lang=python#get-position-by-id) |
| POST | client.create_position | [create-position](https://docs.hrmless.com/api/position?lang=python#create-position) |
| PUT | client.update_postion | [update-position-by-id](https://docs.hrmless.com/api/position?lang=python#update-position-by-id) |
| DELETE | client.delete_position | [delete-position-by-id](https://docs.hrmless.com/api/position?lang=python#delete-position-by-id) |
| GET | client.get_candidates | [get-candidates](https://docs.hrmless.com/api/candidates?lang=python#get-candidates) |
| GET | client.get_candidate_by_id | [get-candidate-by-id](https://docs.hrmless.com/api/candidates?lang=python#get-candidate-by-id) |
| POST | client.create_candidate | [add-candidates](https://docs.hrmless.com/api/candidates?lang=python#add-candidates) |
| PUT | client.update_candidate | [update-candidates](https://docs.hrmless.com/api/candidates?lang=python#update-candidates) |
| DELETE | client.delete_candidate | [delete-candidate-by-id](https://docs.hrmless.com/api/candidates?lang=python#delete-candidate-by-id) |
| GET | client.get_interview | [get-candidate-interview](https://docs.hrmless.com/api/candidates?lang=python#get-candidate-interview) |
| PUT | client.update_interview | [get-candidate-interview](https://docs.hrmless.com/api/candidates?lang=python#get-candidate-interview) |
| GET | client.get_token | used if you want to make an API call that is not built into the SDK |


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

This project is licensed under the terms specified at https://docs.hrmless.com/developer/license

## Contributing

This is a public example repository. For issues or suggestions, please contact HRMLESS support.

## Support

For questions or issues:
- Email: contactus@hrmless.com
- Documentation: https://docs.hrmless.com
- Terms: https://www.hrmless.com/terms-conditions
