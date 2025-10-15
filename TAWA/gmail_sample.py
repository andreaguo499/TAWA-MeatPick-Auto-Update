"""
Minimal Gmail attachment fetcher extracted from the Streamlit app.

Setup steps:
1. Enable the Gmail API in Google Cloud and create an OAuth Desktop App.
2. Download the client credentials JSON file and place it next to this script as `credentials.json`.
3. Install requirements: `pip install google-auth google-auth-oauthlib google-api-python-client`.
4. Fetch attachments: `python gmail_sample.py`.
5. Send a test email: `python gmail_sample.py --send-to someone@example.com --subject "Hi" --body "Test"`.
"""

from __future__ import annotations

import base64
import argparse
from email.message import EmailMessage
import os
import re
from typing import Dict, List, Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
]
CLIENT_SECRETS_FILE = "credentials.json"
TOKEN_FILE = "token.json"


def gmail_authenticate():
    """
    Authenticate with Gmail using OAuth, storing the refresh token in token.json.
    Returns an authorized Gmail API service client.
    """
    if not os.path.exists(CLIENT_SECRETS_FILE):
        raise FileNotFoundError(
            "Missing credentials.json. Follow the steps in the module docstring to create it."
        )

    creds: Optional[Credentials] = None

    if os.path.exists(TOKEN_FILE):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
            print("Loaded existing Gmail credentials from token.json.")
        except Exception as exc:
            print(f"Failed to load token.json ({exc}); removing it and re-authenticating.")
            os.remove(TOKEN_FILE)
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired Gmail credentials...")
            creds.refresh(Request())
        else:
            print("Launching OAuth flow in the browser for Gmail authentication...")
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w", encoding="utf-8") as token_fp:
            token_fp.write(creds.to_json())
            print("Wrote new Gmail credentials to token.json.")

    return build("gmail", "v1", credentials=creds)


def _extract_sender_email(message: Dict) -> Optional[str]:
    """Return the sender email address from the message headers."""
    headers = (message.get("payload") or {}).get("headers", [])
    for header in headers:
        if (header.get("name") or "").lower() == "from":
            value = header.get("value") or ""
            match = re.search(r"<([^>]+)>", value)
            return (match.group(1) if match else value).strip()
    return None


def fetch_unread_pdf_attachments(
    query: str = "is:unread has:attachment filename:pdf",
    max_results: int = 1,
    service=None,
) -> Tuple[List[Dict[str, bytes]], Optional[str], Optional[str]]:
    """
    Fetch PDF attachments from the most recent unread Gmail message matching the query.
    Returns (attachments, message_id, sender_email). Each attachment dict contains filename/bytes/size.
    """
    service = service or gmail_authenticate()
    results = (
        service.users()
        .messages()
        .list(userId="me", q=query, maxResults=max_results)
        .execute()
    )
    messages = results.get("messages", [])
    if not messages:
        print("No matching unread messages with PDF attachments found.")
        return [], None, None

    msg_id = messages[0]["id"]
    message = service.users().messages().get(userId="me", id=msg_id).execute()
    sender = _extract_sender_email(message)

    attachments: List[Dict[str, bytes]] = []
    for part in (message.get("payload") or {}).get("parts", []) or []:
        filename = part.get("filename") or ""
        body = part.get("body") or {}
        attach_id = body.get("attachmentId")
        if filename.lower().endswith(".pdf") and attach_id:
            data = (
                service.users()
                .messages()
                .attachments()
                .get(userId="me", messageId=msg_id, id=attach_id)
                .execute()
            )
            raw = data.get("data", "")
            file_bytes = base64.urlsafe_b64decode(raw)
            attachments.append(
                {"filename": filename, "bytes": file_bytes, "size": len(file_bytes)}
            )

    if attachments:
        print(f"Fetched {len(attachments)} PDF attachment(s) from {sender or 'unknown sender'}.")
    else:
        print("Message did not include downloadable PDF attachments.")

    try:
        service.users().messages().modify(
            userId="me", id=msg_id, body={"removeLabelIds": ["UNREAD", "INBOX"]}
        ).execute()
        print("Marked message as read and archived.")
    except Exception as exc:
        print(f"Could not update Gmail labels: {exc}")

    return attachments, msg_id, sender


def send_email(
    service,
    *,
    sender: Optional[str],
    recipient: str,
    subject: str,
    body: str,
) -> Dict:
    """
    Send a simple plaintext email using the authenticated Gmail account.
    """
    msg = EmailMessage()
    msg["To"] = recipient
    if sender:
        msg["From"] = sender
    msg["Subject"] = subject
    msg.set_content(body)

    raw_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    return (
        service.users()
        .messages()
        .send(userId="me", body={"raw": raw_message})
        .execute()
    )


def main():
    parser = argparse.ArgumentParser(
        description="Minimal Gmail sample for fetching PDF attachments and sending email."
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Fetch unread PDF attachments (default action when no send arguments are provided).",
    )
    parser.add_argument(
        "--send-to",
        default="Andrea.guo@hand-usa.com",
        help="Email address to send a test message.",
    )
    parser.add_argument(
        "--subject",
        default="Test message from Gmail sample",
        help="Subject for the test email.",
    )
    parser.add_argument(
        "--body",
        default="This is a test message sent from the Gmail sample script.",
        help="Plaintext body for the test email.",
    )
    parser.add_argument(
        "--sender",
        default="tawaai99@gmail.com",
        help="Optional From address; defaults to tawaai99@gmail.com.",
    )
    args = parser.parse_args()

    do_fetch = args.fetch
    do_send = True  # Always send email to the default recipient

    if not do_fetch and not do_send:
        parser.error("Nothing to do. Use --fetch and/or --send-to.")

    service = gmail_authenticate()

    if do_fetch:
        attachments, msg_id, sender = fetch_unread_pdf_attachments(service=service)
        if attachments:
            print(f"Message ID: {msg_id}, Sender: {sender}")
            for att in attachments:
                print(f"- {att['filename']} ({att['size']} bytes)")
                # Example: save to disk
                with open(att["filename"], "wb") as fp:
                    fp.write(att["bytes"])
                print(f"  Saved to {att['filename']}")
        else:
            print("No attachments fetched.")

    if do_send:
        response = send_email(
            service,
            sender=args.sender,
            recipient=args.send_to,
            subject=args.subject,
            body=args.body,
        )
        print(f"Sent message to {args.send_to}. Gmail id: {response.get('id')}")


if __name__ == "__main__":
    main()
