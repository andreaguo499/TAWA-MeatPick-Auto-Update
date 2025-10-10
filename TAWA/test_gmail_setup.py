"""
Gmail Setup Test Script
Run this script to verify your Gmail API configuration and test email sending
"""

import sys
from pathlib import Path

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / 'src' / 'orchestrator_legacy'))

from utils.gmail_sender import test_gmail_connection, send_gmail


def main():
    """Test Gmail setup and send a test email"""
    
    print("=" * 60)
    print("Gmail Setup Test Script")
    print("=" * 60)
    
    # Configuration
    credentials_file = "D:/File/AI/TAWA/credentials.json"
    token_file = "D:/File/AI/TAWA/token.pickle"
    
    # Step 1: Test connection
    print("\n[STEP 1] Testing Gmail API connection...")
    print(f"Credentials file: {credentials_file}")
    print(f"Token file: {token_file}")
    
    success = test_gmail_connection(
        credentials_file=credentials_file,
        token_file=token_file
    )
    
    if not success:
        print("\n[ERROR] Gmail connection failed!")
        print("\nPlease ensure:")
        print("1. credentials.json is properly downloaded from Google Cloud Console")
        print("2. Gmail API is enabled in your Google Cloud Project")
        print("3. OAuth 2.0 Client ID is created for Desktop application")
        return
    
    # Step 2: Send test email
    print("\n" + "=" * 60)
    print("[STEP 2] Sending test email...")
    
    # Get user input
    recipient = input("\nEnter recipient email address (or press Enter to skip): ").strip()
    
    if not recipient:
        print("[SKIPPED] Test email not sent")
        print("\nSetup verification completed successfully!")
        print("You can now use Gmail for TAWA email notifications.")
        return
    
    # Send test email
    subject = "[TAWA] Gmail Integration Test"
    body = """Hello,

This is a test email from TAWA (Transfer Order Warehouse Automation) system.

If you receive this email, your Gmail integration is working correctly!

Configuration Details:
- Provider: Gmail API
- Authentication: OAuth 2.0

You can now use Gmail for automated exception reports and notifications.

Best regards,
TAWA Test Script
"""
    
    try:
        result = send_gmail(
            to_addrs=recipient,
            subject=subject,
            body=body,
            from_email=recipient,  # Gmail API uses authenticated user's email
            credentials_file=credentials_file,
            token_file=token_file,
            html=False
        )
        
        if result:
            print(f"\n[SUCCESS] Test email sent to {recipient}")
            print("\nGmail integration is fully functional!")
        else:
            print("\n[ERROR] Failed to send test email")
            
    except Exception as e:
        print(f"\n[ERROR] Exception occurred: {e}")
    
    print("\n" + "=" * 60)
    print("Setup verification completed!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        import traceback
        traceback.print_exc()

