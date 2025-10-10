"""
Gmail Email Sender Module
Handles email sending via Gmail API using OAuth2 authentication
"""

import os
import base64
import pickle
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


# Gmail API scopes - only send permission needed
SCOPES = ['https://www.googleapis.com/auth/gmail.send']


def get_gmail_service(credentials_file: str, token_file: str = None):
    """
    Authenticate and return Gmail API service
    
    Args:
        credentials_file: Path to credentials.json from Google Cloud Console
        token_file: Path to token.pickle for storing auth tokens (default: same dir as credentials)
        
    Returns:
        Gmail API service object
    """
    creds = None
    
    # Default token file location
    if token_file is None:
        creds_path = Path(credentials_file)
        token_file = creds_path.parent / "token.pickle"
    
    token_path = Path(token_file)
    
    # Load existing token if available
    if token_path.exists():
        try:
            with open(token_path, 'rb') as token:
                creds = pickle.load(token)
        except Exception as e:
            print(f"[WARNING] Failed to load existing token: {e}")
            creds = None
    
    # Refresh or create new credentials
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                print("[INFO] Refreshing access token...")
                creds.refresh(Request())
            except Exception as e:
                print(f"[WARNING] Token refresh failed: {e}")
                creds = None
        
        # If still no valid credentials, trigger OAuth flow
        if not creds:
            if not Path(credentials_file).exists():
                raise FileNotFoundError(
                    f"Credentials file not found: {credentials_file}\n"
                    "Please download credentials.json from Google Cloud Console:\n"
                    "1. Go to https://console.cloud.google.com/\n"
                    "2. Enable Gmail API\n"
                    "3. Create OAuth 2.0 credentials\n"
                    "4. Download credentials.json"
                )
            
            print("[INFO] Starting OAuth2 authentication flow...")
            print("[INFO] A browser window will open for you to authorize the application")
            
            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_file, SCOPES
            )
            creds = flow.run_local_server(port=0)
            
            print("[SUCCESS] Authentication successful!")
        
        # Save credentials for future use
        try:
            token_path.parent.mkdir(parents=True, exist_ok=True)
            with open(token_path, 'wb') as token:
                pickle.dump(creds, token)
            print(f"[INFO] Token saved to: {token_path}")
        except Exception as e:
            print(f"[WARNING] Failed to save token: {e}")
    
    # Build and return service
    try:
        service = build('gmail', 'v1', credentials=creds)
        return service
    except Exception as e:
        raise Exception(f"Failed to build Gmail service: {e}")


def create_message_with_attachment(
    sender: str,
    to: str,
    subject: str,
    body: str,
    cc: str = None,
    bcc: str = None,
    attachments: list = None,
    html: bool = False
):
    """
    Create email message with optional attachments
    
    Args:
        sender: Sender email address
        to: Recipient email address(es), semicolon separated
        subject: Email subject
        body: Email body content
        cc: CC recipients (optional)
        bcc: BCC recipients (optional)
        attachments: List of file paths to attach
        html: If True, send as HTML email
        
    Returns:
        dict: Message object ready to send
    """
    message = MIMEMultipart()
    message['from'] = sender
    message['to'] = to
    message['subject'] = subject
    
    if cc:
        message['cc'] = cc
    if bcc:
        message['bcc'] = bcc
    
    # Add body
    if html:
        msg_body = MIMEText(body, 'html')
    else:
        msg_body = MIMEText(body, 'plain')
    message.attach(msg_body)
    
    # Add attachments
    if attachments:
        for file_path in attachments:
            file_path = Path(file_path)
            if not file_path.exists():
                print(f"[WARNING] Attachment not found: {file_path}")
                continue
            
            try:
                with open(file_path, 'rb') as f:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(f.read())
                
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename="{file_path.name}"'
                )
                message.attach(part)
            except Exception as e:
                print(f"[ERROR] Failed to attach file {file_path}: {e}")
    
    # Encode message
    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
    return {'raw': raw_message}


def send_gmail(
    to_addrs,
    subject,
    body,
    cc=None,
    bcc=None,
    attachments=None,
    from_email=None,
    credentials_file=None,
    token_file=None,
    html=False
):
    """
    Send email via Gmail API
    
    Args:
        to_addrs: Recipient email(s), can be string or list
        subject: Email subject
        body: Email body
        cc: CC recipients (optional)
        bcc: BCC recipients (optional)
        attachments: List of file paths to attach
        from_email: Sender email address
        credentials_file: Path to credentials.json
        token_file: Path to token.pickle (optional)
        html: If True, send as HTML email
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        # Normalize email addresses
        def norm_addr(x):
            if x is None:
                return None
            if isinstance(x, (list, tuple, set)):
                return ", ".join(map(str, x))  # Gmail uses comma separation
            return str(x)
        
        to_str = norm_addr(to_addrs)
        cc_str = norm_addr(cc)
        bcc_str = norm_addr(bcc)
        
        # Get Gmail service
        service = get_gmail_service(credentials_file, token_file)
        
        # Create message
        message = create_message_with_attachment(
            sender=from_email,
            to=to_str,
            subject=subject,
            body=body,
            cc=cc_str,
            bcc=bcc_str,
            attachments=attachments,
            html=html
        )
        
        # Send message
        sent_message = service.users().messages().send(
            userId='me',
            body=message
        ).execute()
        
        print(f"[SUCCESS] Email sent successfully (Message ID: {sent_message['id']})")
        return True
        
    except HttpError as error:
        print(f"[ERROR] Gmail API error: {error}")
        return False
    except Exception as e:
        print(f"[ERROR] Failed to send email: {e}")
        return False


def test_gmail_connection(credentials_file: str, token_file: str = None):
    """
    Test Gmail API connection
    
    Args:
        credentials_file: Path to credentials.json
        token_file: Path to token.pickle (optional)
        
    Returns:
        bool: True if connection successful
    """
    try:
        service = get_gmail_service(credentials_file, token_file)
        
        # Test by getting user profile
        profile = service.users().getProfile(userId='me').execute()
        email = profile.get('emailAddress', 'Unknown')
        
        print(f"[SUCCESS] Gmail connection successful!")
        print(f"[INFO] Authenticated as: {email}")
        return True
        
    except Exception as e:
        print(f"[ERROR] Gmail connection failed: {e}")
        return False

