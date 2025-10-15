#!/usr/bin/env python3
"""
Gmail Re-authentication Script
This script will re-authenticate with Gmail using tawaai99@gmail.com account.
"""

import os
import sys
from pathlib import Path

# Add project root to Python path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / 'src'))

from src.utils.gmail_email import GmailEmailService

def main():
    print("Gmail Re-authentication Script")
    print("=" * 40)
    
    # Check if credentials file exists
    credentials_path = "credentials.json"
    if not os.path.exists(credentials_path):
        print(f"[ERROR] Missing {credentials_path}")
        print("Please ensure credentials.json is in the current directory")
        return False
    
    print(f"[INFO] Using credentials file: {credentials_path}")
    
    # Create Gmail service instance
    gmail_service = GmailEmailService(
        credentials_path=credentials_path,
        token_path="token.json"
    )
    
    try:
        print("[INFO] Starting Gmail authentication...")
        print("[INFO] This will open a browser window for OAuth authentication")
        print("[INFO] Please login with tawaai99@gmail.com account")
        
        # Authenticate (this will open browser for OAuth)
        service = gmail_service.authenticate()
        
        print("[SUCCESS] Gmail authentication completed!")
        print("[INFO] Token saved to token.json")
        
        # Test authentication by getting profile
        try:
            profile = service.users().getProfile(userId='me').execute()
            email = profile.get('emailAddress', 'Unknown')
            print(f"[INFO] Authenticated as: {email}")
            
            if email != "tawaai99@gmail.com":
                print(f"[WARNING] Expected tawaai99@gmail.com but got {email}")
                print("[WARNING] Please ensure you logged in with the correct account")
                return False
            else:
                print("[SUCCESS] Correct account authenticated!")
                return True
                
        except Exception as e:
            print(f"[ERROR] Failed to get profile: {e}")
            return False
            
    except Exception as e:
        print(f"[ERROR] Authentication failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if success:
        print("\n[SUCCESS] Gmail re-authentication completed successfully!")
        print("You can now run 'python main.py' with correct sender address")
    else:
        print("\n[ERROR] Gmail re-authentication failed!")
        print("Please check your credentials.json file and try again")

