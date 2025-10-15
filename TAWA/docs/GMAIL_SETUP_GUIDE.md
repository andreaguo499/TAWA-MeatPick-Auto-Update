# Gmail Integration Setup Guide

This guide will help you configure Gmail integration for TAWA email notifications.

## Overview

TAWA now supports Gmail as an alternative to Outlook for sending email notifications. This uses Google's OAuth2 authentication for secure, cross-platform email sending.

## Prerequisites

1. ✅ You already have `credentials.json` at `D:\File\AI\TAWA\credentials.json`
2. A Google account with Gmail access
3. Python packages (will be installed in setup)

## Step-by-Step Setup

### Step 1: Install Required Python Packages

Run the following command in your terminal (make sure you're in the TAWA directory):

```bash
pip install google-auth google-auth-oauthlib google-api-python-client
```

Or install all dependencies from the updated `requirements.txt`:

```bash
pip install -r requirements.txt
```

### Step 2: Verify credentials.json Location

Your `credentials.json` file should already be at:
```
D:\File\AI\TAWA\credentials.json
```

This file contains your OAuth2 client credentials from Google Cloud Console.

**Note:** If you don't have this file yet, follow the "How to Create credentials.json" section below.

### Step 3: Configure config.yml

The configuration file has already been updated for Gmail. Verify these settings in `config/config.yml`:

```yaml
email:
  enabled: true
  provider: "gmail"  # Use "gmail" for Gmail, "outlook" for Outlook
  to_addrs: "Andrea.guo@hand-usa.com"
  cc_addrs: null
  from_addr: null
  
  # Gmail OAuth2 configuration
  gmail_credentials: "credentials.json"
  gmail_token: "token.json"
```

**Configuration Options:**
- `provider`: Set to `"gmail"` for Gmail or `"outlook"` for Outlook
- `gmail_credentials`: Path to your OAuth2 credentials file
- `gmail_token`: Path where the OAuth token will be stored (auto-generated)

### Step 4: First-Time Authentication

The first time you run TAWA with Gmail enabled, it will:

1. Open a browser window for OAuth2 authentication
2. Ask you to sign in with your Google account
3. Request permission to send emails on your behalf
4. Save the authentication token to `token.json` for future use

**Important:** This is a one-time setup. After authentication, `token.json` will be created and used for future email sending.

### Step 5: Test the Email Functionality

You can test email sending independently using the Gmail sample script:

```bash
# Test basic email sending
python gmail_sample.py --send-to your.email@example.com --subject "Test Email" --body "This is a test"

# Test with your configured email
python gmail_sample.py --send-to Andrea.guo@hand-usa.com --subject "[TAWA Test]" --body "Gmail integration test"
```

### Step 6: Run TAWA with Gmail

Simply run your TAWA orchestrator as usual:

```bash
python main.py
```

Or from the src/orchestrator_legacy directory:

```bash
python src/orchestrator_legacy/main.py
```

When processing completes and exceptions are found, TAWA will:
1. Generate an exception report (Excel file)
2. Authenticate with Gmail (if not already authenticated)
3. Send an email with the report attached
4. Log the email sending status

## How to Create credentials.json

If you don't have `credentials.json` yet, follow these steps:

### 1. Create a Google Cloud Project

1. Visit [Google Cloud Console](https://console.cloud.google.com)
2. Click the project selector (top-left)
3. Click **New Project**
4. Enter a project name (e.g., "TAWA Email Integration")
5. Click **Create**

### 2. Enable Gmail API

1. With your project selected, go to **APIs & Services → Library**
2. Search for "Gmail API"
3. Click on it and click **Enable**

### 3. Configure OAuth Consent Screen

1. Go to **APIs & Services → OAuth consent screen**
2. Choose **External** user type (unless you have a Google Workspace domain)
3. Click **Create**
4. Fill in the required information:
   - App name: `TAWA Email Sender`
   - User support email: Your email
   - Developer contact email: Your email
5. Click **Save and Continue**
6. On the **Scopes** page, click **Add or Remove Scopes**
7. Add these Gmail scopes:
   - `https://www.googleapis.com/auth/gmail.send`
   - `https://www.googleapis.com/auth/gmail.modify`
8. Click **Update** and then **Save and Continue**
9. On **Test users**, click **Add Users** and add your email
10. Click **Save and Continue**

### 4. Create OAuth Client Credentials

1. Go to **APIs & Services → Credentials**
2. Click **Create Credentials → OAuth client ID**
3. Select **Desktop app** as the application type
4. Name it "TAWA Desktop Client"
5. Click **Create**
6. Click **Download JSON** to download the credentials
7. Rename the downloaded file to `credentials.json`
8. Move it to `D:\File\AI\TAWA\credentials.json`

## Troubleshooting

### Issue: "Missing credentials.json"

**Solution:** Ensure the file is at the correct location specified in `config.yml`. Default is `credentials.json` in the project root.

### Issue: "Token has been expired or revoked"

**Solution:** Delete `token.json` and run the script again. This will trigger a new OAuth flow.

```bash
del token.json
python main.py
```

### Issue: "Access blocked: This app's request is invalid"

**Solution:** Make sure you've added your email as a test user in the OAuth consent screen configuration.

### Issue: Email not sending

**Check the following:**
1. `email.enabled` is `true` in `config.yml`
2. `email.provider` is set to `"gmail"`
3. You have completed OAuth authentication
4. The exception report was generated successfully
5. Check console output for error messages

### Issue: "pywin32 not available" warning

**This is normal** if you're only using Gmail. The system will gracefully fallback to Gmail when Outlook is not available. You can ignore this warning.

## Configuration Reference

### Full Email Configuration Example

```yaml
email:
  enabled: true
  provider: "gmail"
  to_addrs: 
    - "Andrea.guo@hand-usa.com"
    - "team@example.com"
  cc_addrs:
    - "manager@example.com"
  from_addr: null
  gmail_credentials: "credentials.json"
  gmail_token: "token.json"
```

### Multiple Recipients

You can specify multiple recipients in several ways:

**YAML list:**
```yaml
to_addrs:
  - "user1@example.com"
  - "user2@example.com"
```

**Comma-separated string:**
```yaml
to_addrs: "user1@example.com, user2@example.com"
```

## Switching Between Gmail and Outlook

To switch between email providers, simply change the `provider` setting in `config.yml`:

**For Gmail:**
```yaml
email:
  provider: "gmail"
  gmail_credentials: "credentials.json"
  gmail_token: "token.json"
```

**For Outlook:**
```yaml
email:
  provider: "outlook"
  from_addr: "Andrea.guo@hand-usa.com"
```

## Security Considerations

1. **credentials.json** contains sensitive OAuth client credentials
   - Do NOT commit this file to version control
   - Add it to `.gitignore`

2. **token.json** contains your personal OAuth access tokens
   - Do NOT commit this file to version control
   - Add it to `.gitignore`
   - Keep it secure as it allows sending emails from your account

3. **OAuth Scopes** - The app only requests necessary permissions:
   - `gmail.send`: Send emails on your behalf
   - `gmail.modify`: Mark emails as read (used by fetch functions)

## Testing Checklist

- [ ] Install required packages (`pip install -r requirements.txt`)
- [ ] Verify `credentials.json` exists at correct path
- [ ] Update `config.yml` with Gmail settings
- [ ] Test authentication with `gmail_sample.py`
- [ ] Run TAWA and verify email sending
- [ ] Check that exception report is attached
- [ ] Verify email arrives in recipient inbox

## Advanced Usage

### Custom Credentials Path

If you want to store credentials elsewhere, update the config:

```yaml
email:
  gmail_credentials: "D:/secure/gmail/credentials.json"
  gmail_token: "D:/secure/gmail/token.json"
```

### Programmatic Email Sending

You can use the Gmail email utility in your own scripts:

```python
from utils.gmail_email import send_email_gmail

send_email_gmail(
    to_addrs="recipient@example.com",
    subject="Test Email",
    body="This is a test message",
    attachments=["report.xlsx"],
    credentials_path="credentials.json"
)
```

## Support

If you encounter issues not covered in this guide:

1. Check the console output for detailed error messages
2. Verify all configuration settings
3. Review Google Cloud Console for API enablement
4. Ensure test users are properly configured
5. Check that OAuth consent screen is properly set up

## Next Steps

After successful Gmail integration:

1. ✅ Test with dry-run mode first
2. ✅ Verify emails are received with correct attachments
3. ✅ Configure production email recipients
4. ✅ Set up email filtering rules (optional)
5. ✅ Document your specific email workflow

---

**Last Updated:** October 10, 2025
**TAWA Version:** Compatible with orchestrator_legacy



