"""
Test Gmail Integration for TAWA

This script tests the Gmail email functionality to ensure proper configuration
before running the full TAWA orchestrator.

Usage:
    python test_gmail_integration.py
    python test_gmail_integration.py --to your.email@example.com
"""

import argparse
import os
import sys
from pathlib import Path
from datetime import datetime

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from utils.gmail_email import send_email_gmail, get_gmail_service


def check_credentials():
    """Check if credentials.json exists"""
    credentials_path = "credentials.json"
    
    print("=" * 60)
    print("Step 1: Checking for credentials.json")
    print("=" * 60)
    
    if os.path.exists(credentials_path):
        print(f"✅ Found credentials.json at: {Path(credentials_path).absolute()}")
        return True
    else:
        print(f"❌ credentials.json not found at: {Path(credentials_path).absolute()}")
        print("\nPlease follow these steps:")
        print("1. Go to https://console.cloud.google.com")
        print("2. Enable Gmail API")
        print("3. Create OAuth2 Desktop App credentials")
        print("4. Download credentials.json to project root")
        print("\nSee docs/GMAIL_SETUP_GUIDE.md for detailed instructions.")
        return False


def test_authentication():
    """Test Gmail OAuth2 authentication"""
    print("\n" + "=" * 60)
    print("Step 2: Testing Gmail Authentication")
    print("=" * 60)
    
    try:
        gmail_service = get_gmail_service()
        print("🔐 Authenticating with Gmail...")
        service = gmail_service.authenticate()
        print("✅ Gmail authentication successful!")
        
        # Check if token.json was created
        if os.path.exists("token.json"):
            print(f"✅ Token saved to: {Path('token.json').absolute()}")
        
        return True
    except FileNotFoundError as e:
        print(f"❌ Authentication failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Authentication error: {e}")
        return False


def test_send_email(recipient_email):
    """Test sending a simple email"""
    print("\n" + "=" * 60)
    print("Step 3: Testing Email Sending")
    print("=" * 60)
    
    subject = "[TAWA Test] Gmail Integration Test"
    body = f"""This is a test email from TAWA Gmail Integration.

Test Information:
- Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Recipient: {recipient_email}
- Integration: Gmail OAuth2

If you receive this email, your Gmail integration is working correctly!

Best regards,
TAWA Automation System
"""
    
    print(f"📧 Sending test email to: {recipient_email}")
    print(f"   Subject: {subject}")
    
    try:
        success = send_email_gmail(
            to_addrs=recipient_email,
            subject=subject,
            body=body,
            html=False
        )
        
        if success:
            print("✅ Email sent successfully!")
            print(f"   Please check inbox: {recipient_email}")
            return True
        else:
            print("❌ Email sending failed")
            return False
            
    except Exception as e:
        print(f"❌ Email sending error: {e}")
        return False


def test_send_with_attachment(recipient_email):
    """Test sending email with attachment"""
    print("\n" + "=" * 60)
    print("Step 4: Testing Email with Attachment")
    print("=" * 60)
    
    # Create a simple test file
    test_file = Path("test_attachment.txt")
    test_content = f"""TAWA Gmail Integration Test
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

This is a test attachment to verify that Gmail can send emails with attachments.
"""
    
    print(f"📄 Creating test attachment: {test_file}")
    test_file.write_text(test_content, encoding='utf-8')
    
    subject = "[TAWA Test] Gmail Attachment Test"
    body = f"""This is an attachment test from TAWA Gmail Integration.

Test Information:
- Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Attachment: {test_file.name}
- Size: {test_file.stat().st_size} bytes

Please verify that the attachment is received correctly.

Best regards,
TAWA Automation System
"""
    
    print(f"📧 Sending email with attachment to: {recipient_email}")
    
    try:
        success = send_email_gmail(
            to_addrs=recipient_email,
            subject=subject,
            body=body,
            attachments=[test_file],
            html=False
        )
        
        if success:
            print("✅ Email with attachment sent successfully!")
            print(f"   Please check inbox and verify attachment: {recipient_email}")
        else:
            print("❌ Email with attachment sending failed")
        
        # Clean up test file
        if test_file.exists():
            test_file.unlink()
            print(f"🗑️  Cleaned up test file: {test_file}")
        
        return success
        
    except Exception as e:
        print(f"❌ Attachment email error: {e}")
        
        # Clean up test file on error
        if test_file.exists():
            test_file.unlink()
        
        return False


def main():
    """Main test function"""
    parser = argparse.ArgumentParser(
        description="Test Gmail integration for TAWA",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument(
        "--to",
        type=str,
        default="Andrea.guo@hand-usa.com",
        help="Recipient email address for test emails"
    )
    
    parser.add_argument(
        "--skip-auth",
        action="store_true",
        help="Skip authentication test (useful if already authenticated)"
    )
    
    parser.add_argument(
        "--skip-attachment",
        action="store_true",
        help="Skip attachment test"
    )
    
    args = parser.parse_args()
    
    print("\n" + "=" * 60)
    print("TAWA Gmail Integration Test Suite")
    print("=" * 60)
    print(f"Recipient: {args.to}")
    print("=" * 60)
    
    results = {
        "credentials": False,
        "authentication": False,
        "simple_email": False,
        "attachment_email": False
    }
    
    # Step 1: Check credentials
    results["credentials"] = check_credentials()
    if not results["credentials"]:
        print("\n❌ Test suite failed: credentials.json not found")
        return
    
    # Step 2: Test authentication
    if not args.skip_auth:
        results["authentication"] = test_authentication()
        if not results["authentication"]:
            print("\n❌ Test suite failed: authentication failed")
            return
    else:
        print("\n⏭️  Skipping authentication test")
        results["authentication"] = True
    
    # Step 3: Test simple email
    results["simple_email"] = test_send_email(args.to)
    
    # Step 4: Test email with attachment
    if not args.skip_attachment:
        results["attachment_email"] = test_send_with_attachment(args.to)
    else:
        print("\n⏭️  Skipping attachment test")
        results["attachment_email"] = True
    
    # Print summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    status_icon = lambda x: "✅" if x else "❌"
    print(f"{status_icon(results['credentials'])} Credentials Check")
    print(f"{status_icon(results['authentication'])} Gmail Authentication")
    print(f"{status_icon(results['simple_email'])} Simple Email")
    print(f"{status_icon(results['attachment_email'])} Email with Attachment")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n🎉 All tests passed! Gmail integration is ready.")
        print("\nNext steps:")
        print("1. Update config/config.yml to set email.provider='gmail'")
        print("2. Run TAWA with: python main.py")
        print("3. Exception reports will be emailed automatically")
    else:
        print("\n⚠️  Some tests failed. Please review errors above.")
        print("\nSee docs/GMAIL_SETUP_GUIDE.md for troubleshooting.")
    
    print("=" * 60)


if __name__ == "__main__":
    main()

