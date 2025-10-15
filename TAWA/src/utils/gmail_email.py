"""
Gmail Email Utility Module

This module provides Gmail-based email sending functionality using OAuth2 authentication.
It replaces the Outlook-based email sending for cross-platform compatibility.

Setup Requirements:
1. credentials.json file (OAuth2 client credentials from Google Cloud Console)
2. First-time authentication will generate token.json for future use
3. Required scopes: gmail.send, gmail.modify
"""

from __future__ import annotations

import base64
import os
import mimetypes
from email.message import EmailMessage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Optional, List, Union

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Gmail API scopes
SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
]

# Default file paths (can be overridden)
DEFAULT_CREDENTIALS_FILE = "credentials.json"
DEFAULT_TOKEN_FILE = "token.json"


class GmailEmailService:
    """Gmail Email Service using OAuth2 authentication"""
    
    def __init__(self, credentials_path: str = None, token_path: str = None):
        """
        Initialize Gmail Email Service
        
        Args:
            credentials_path: Path to credentials.json (OAuth2 client credentials)
            token_path: Path to token.json (stored OAuth2 tokens)
        """
        self.credentials_path = credentials_path or DEFAULT_CREDENTIALS_FILE
        self.token_path = token_path or DEFAULT_TOKEN_FILE
        self._service = None
    
    def authenticate(self):
        """
        Authenticate with Gmail using OAuth2
        
        Returns:
            Gmail API service object
        """
        if not os.path.exists(self.credentials_path):
            raise FileNotFoundError(
                f"Missing {self.credentials_path}. Please follow the setup instructions to create it.\n"
                "See README.md for OAuth2 setup steps."
            )
        
        creds: Optional[Credentials] = None
        
        # Load existing token if available
        if os.path.exists(self.token_path):
            try:
                creds = Credentials.from_authorized_user_file(self.token_path, SCOPES)
                print(f"[Gmail] Loaded existing credentials from {self.token_path}")
            except Exception as exc:
                print(f"[Gmail] Failed to load {self.token_path} ({exc}); re-authenticating...")
                if os.path.exists(self.token_path):
                    os.remove(self.token_path)
                creds = None
        
        # Refresh or obtain new credentials
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                print("[Gmail] Refreshing expired credentials...")
                creds.refresh(Request())
            else:
                print("[Gmail] Launching OAuth flow in browser for authentication...")
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_path, SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # Save credentials for future use
            with open(self.token_path, "w", encoding="utf-8") as token_fp:
                token_fp.write(creds.to_json())
                print(f"[Gmail] Saved credentials to {self.token_path}")
        
        self._service = build("gmail", "v1", credentials=creds)
        return self._service
    
    @property
    def service(self):
        """Get authenticated Gmail service (lazy initialization)"""
        if self._service is None:
            self.authenticate()
        return self._service
    
    def send_email(
        self,
        to_addrs: Union[str, List[str]],
        subject: str,
        body: str,
        cc: Union[str, List[str]] = None,
        bcc: Union[str, List[str]] = None,
        attachments: List[Union[str, Path]] = None,
        from_addr: str = None,
        html: bool = False,
    ) -> dict:
        """
        Send email via Gmail API
        
        Args:
            to_addrs: Recipient email address(es)
            subject: Email subject
            body: Email body (plain text or HTML)
            cc: CC recipient(s)
            bcc: BCC recipient(s)
            attachments: List of file paths to attach
            from_addr: Sender email (optional, defaults to authenticated account)
            html: If True, send as HTML email
            
        Returns:
            dict: Gmail API response with message ID
        """
        try:
            # Create message
            if attachments:
                message = self._create_message_with_attachments(
                    to_addrs, subject, body, cc, bcc, attachments, from_addr, html
                )
            else:
                message = self._create_simple_message(
                    to_addrs, subject, body, cc, bcc, from_addr, html
                )
            
            # Send message
            result = (
                self.service.users()
                .messages()
                .send(userId="me", body={"raw": message})
                .execute()
            )
            
            print(f"[Gmail] Email sent successfully. Message ID: {result.get('id')}")
            return result
            
        except HttpError as error:
            print(f"[Gmail] An error occurred: {error}")
            raise
    
    def _normalize_addresses(self, addrs: Union[str, List[str]]) -> str:
        """Convert address list to comma-separated string"""
        if addrs is None:
            return ""
        if isinstance(addrs, (list, tuple, set)):
            return ", ".join(map(str, addrs))
        return str(addrs)
    
    def _create_simple_message(
        self,
        to_addrs: Union[str, List[str]],
        subject: str,
        body: str,
        cc: Union[str, List[str]] = None,
        bcc: Union[str, List[str]] = None,
        from_addr: str = None,
        html: bool = False,
    ) -> str:
        """Create a simple email message (no attachments)"""
        msg = EmailMessage()
        
        msg["To"] = self._normalize_addresses(to_addrs)
        if cc:
            msg["Cc"] = self._normalize_addresses(cc)
        if bcc:
            msg["Bcc"] = self._normalize_addresses(bcc)
        if from_addr:
            msg["From"] = from_addr
        msg["Subject"] = subject
        
        if html:
            msg.set_content(body, subtype='html')
        else:
            msg.set_content(body)
        
        return base64.urlsafe_b64encode(msg.as_bytes()).decode()
    
    def _create_message_with_attachments(
        self,
        to_addrs: Union[str, List[str]],
        subject: str,
        body: str,
        cc: Union[str, List[str]] = None,
        bcc: Union[str, List[str]] = None,
        attachments: List[Union[str, Path]] = None,
        from_addr: str = None,
        html: bool = False,
    ) -> str:
        """Create an email message with attachments"""
        msg = MIMEMultipart()
        
        msg["To"] = self._normalize_addresses(to_addrs)
        if cc:
            msg["Cc"] = self._normalize_addresses(cc)
        if bcc:
            msg["Bcc"] = self._normalize_addresses(bcc)
        if from_addr:
            msg["From"] = from_addr
        msg["Subject"] = subject
        
        # Add body
        if html:
            msg.attach(MIMEText(body, 'html'))
        else:
            msg.attach(MIMEText(body, 'plain'))
        
        # Add attachments
        if attachments:
            for file_path in attachments:
                self._attach_file(msg, file_path)
        
        return base64.urlsafe_b64encode(msg.as_bytes()).decode()
    
    def _attach_file(self, msg: MIMEMultipart, file_path: Union[str, Path]):
        """Attach a file to the message"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            print(f"[Gmail] Warning: Attachment not found: {file_path}")
            return
        
        # Guess content type
        content_type, encoding = mimetypes.guess_type(str(file_path))
        
        if content_type is None or encoding is not None:
            content_type = 'application/octet-stream'
        
        main_type, sub_type = content_type.split('/', 1)
        
        # Read file and attach
        with open(file_path, 'rb') as fp:
            attachment = MIMEBase(main_type, sub_type)
            attachment.set_payload(fp.read())
        
        encoders.encode_base64(attachment)
        attachment.add_header(
            'Content-Disposition',
            f'attachment; filename="{file_path.name}"'
        )
        
        msg.attach(attachment)
        print(f"[Gmail] Attached file: {file_path.name}")


# Singleton instance
_gmail_service = None


def get_gmail_service(credentials_path: str = None, token_path: str = None) -> GmailEmailService:
    """
    Get or create Gmail service singleton instance
    
    Args:
        credentials_path: Path to credentials.json
        token_path: Path to token.json
        
    Returns:
        GmailEmailService instance
    """
    global _gmail_service
    
    if _gmail_service is None:
        _gmail_service = GmailEmailService(credentials_path, token_path)
    
    return _gmail_service


def send_email_gmail(
    to_addrs: Union[str, List[str]],
    subject: str,
    body: str,
    cc: Union[str, List[str]] = None,
    bcc: Union[str, List[str]] = None,
    attachments: List[Union[str, Path]] = None,
    from_addr: str = None,
    html: bool = False,
    credentials_path: str = None,
    token_path: str = None,
) -> bool:
    """
    Send email via Gmail (convenience function)
    
    This function provides a similar interface to the Outlook send_email function
    for easy migration.
    
    Args:
        to_addrs: Recipient email address(es)
        subject: Email subject
        body: Email body
        cc: CC recipient(s)
        bcc: BCC recipient(s)
        attachments: List of file paths to attach
        from_addr: Sender email (optional)
        html: If True, send as HTML email
        credentials_path: Path to credentials.json (optional)
        token_path: Path to token.json (optional)
        
    Returns:
        bool: True if email sent successfully
    """
    try:
        gmail_service = get_gmail_service(credentials_path, token_path)
        gmail_service.send_email(
            to_addrs=to_addrs,
            subject=subject,
            body=body,
            cc=cc,
            bcc=bcc,
            attachments=attachments,
            from_addr=from_addr,
            html=html,
        )
        return True
    except Exception as e:
        print(f"[Gmail] Failed to send email: {e}")
        return False



