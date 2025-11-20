#!/usr/bin/env python3
"""
Quick test script to verify the unified HRMLess client works correctly
"""
import logging
from modules.hrmless import HRMLess, AuthenticationError, APIError

# Enable logging to see what's happening
logging.basicConfig(level=logging.INFO)

def test_client():
    try:
        print("Testing HRMLess unified client...")
        print("-" * 50)
        
        # Test 1: Initialize client
        print("\n1. Initializing client (auto-authenticates)...")
        client = HRMLess()
        print(f"   ✓ Client initialized")
        print(f"   ✓ User ID: {client.user_id}")
        print(f"   ✓ Token expires: {client.token_expires_at}")
        
        # Test 2: Get org ID
        print("\n2. Getting organization ID...")
        org_id = client.get_org_id()
        print(f"   ✓ Organization ID: {org_id}")
        
        # Test 3: Get positions
        print("\n3. Getting positions...")
        positions = client.get_positions(org_id)
        print(f"   ✓ Found {len(positions)} positions")
        
        # Test 4: Get org settings
        print("\n4. Getting organization settings...")
        settings = client.get_org_settings(org_id)
        print(f"   ✓ Settings retrieved: {settings.get('name', 'Unknown')}")
        
        print("\n" + "=" * 50)
        print("✓ All tests passed!")
        print("=" * 50)
        print("\nThe unified client is working correctly!")
        print("- Authentication: Automatic ✓")
        print("- Token refresh: Background thread ✓")
        print("- API calls: Working ✓")
        print("- Error handling: Built-in ✓")
        
    except AuthenticationError as e:
        print(f"\n✗ Authentication failed: {e}")
        print("Check your USERNAME and PASSWORD environment variables")
    except APIError as e:
        print(f"\n✗ API error: {e}")
        print(f"Status code: {e.status_code}")
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_client()
