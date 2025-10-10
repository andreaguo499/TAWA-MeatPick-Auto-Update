# Gmail Integration Setup Guide for TAWA

This guide will help you switch from Outlook to Gmail for email notifications in the TAWA system.

## Prerequisites

- Python 3.7 or higher
- Google Account with Gmail
- Access to Google Cloud Console

---

## Step 1: Google Cloud Console Setup

### 1.1 Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click on the project dropdown at the top
3. Click "New Project"
4. Enter project name: `TAWA Email Integration` (or any name you prefer)
5. Click "Create"

### 1.2 Enable Gmail API

1. In the Google Cloud Console, go to "APIs & Services" > "Library"
2. Search for "Gmail API"
3. Click on "Gmail API"
4. Click "Enable"

### 1.3 Create OAuth 2.0 Credentials

1. Go to "APIs & Services" > "Credentials"
2. Click "+ CREATE CREDENTIALS" at the top
3. Select "OAuth client ID"
4. If prompted, configure the OAuth consent screen:
   - User Type: Select "External" (unless you have a Google Workspace)
   - Click "Create"
   - Fill in required fields:
     - App name: `TAWA Email`
     - User support email: Your email
     - Developer contact email: Your email
   - Click "Save and Continue"
   - Skip "Scopes" page (click "Save and Continue")
   - Add your email to "Test users" (click "+ ADD USERS")
   - Click "Save and Continue"

5. Back to "Create OAuth client ID":
   - Application type: Select "Desktop app"
   - Name: `TAWA Desktop Client`
   - Click "Create"

6. Download the credentials:
   - Click the download button (⬇️) next to your newly created OAuth client
   - Save the file as `credentials.json`
   - **Move this file to: `D:\File\AI\TAWA\credentials.json`**

---

## Step 2: Install Required Python Packages

Run the following command to install the necessary packages:

```powershell
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

Or update from requirements.txt:

```powershell
pip install -r requirements.txt
```

---

## Step 3: Configure TAWA to Use Gmail

The configuration file `config/config.yml` has already been updated. Verify these settings:

```yaml
email:
  enabled: true
  provider: "gmail"  # Changed from "outlook"
  to_addrs: "Andrea.guo@hand-usa.com"
  cc_addrs: null
  from_email: "Andrea.guo@hand-usa.com"  # Your Gmail address
  
  gmail:
    credentials_file: "D:/File/AI/TAWA/credentials.json"
    token_file: "D:/File/AI/TAWA/token.pickle"
```

**Important Notes:**
- `credentials_file`: Path to the credentials.json you downloaded
- `token_file`: Path where OAuth token will be stored (auto-generated on first use)
- `from_email`: Must match the Gmail account you'll authenticate with

---

## Step 4: First-Time Authentication

The first time you run TAWA with Gmail, you'll need to authenticate:

### 4.1 Run the Test Script

```powershell
python test_gmail_setup.py
```

### 4.2 Complete OAuth Flow

1. A browser window will automatically open
2. Sign in with your Google account
3. You may see a warning "Google hasn't verified this app"
   - Click "Advanced"
   - Click "Go to TAWA Email (unsafe)"
4. Grant permissions:
   - Review the permissions (send email via Gmail)
   - Click "Continue"
5. You may see "Google hasn't verified this app" again
   - This is normal for personal projects
   - Click "Continue" or "Allow"

### 4.3 Verify Setup

After authentication:
- The test script will confirm connection success
- A `token.pickle` file will be created at `D:\File\AI\TAWA\token.pickle`
- You can send a test email to verify everything works

---

## Step 5: Run TAWA with Gmail

Now you can run TAWA normally, and it will use Gmail for email notifications:

```powershell
python src/orchestrator_legacy/main.py
```

**What happens:**
- TAWA will automatically use Gmail API for sending emails
- The stored token (`token.pickle`) will be used for authentication
- No browser window will open on subsequent runs (token auto-refreshes)
- Exception reports will be sent via Gmail

---

## Troubleshooting

### Issue: "Credentials file not found"

**Solution:**
- Verify `credentials.json` exists at `D:\File\AI\TAWA\credentials.json`
- Check the path in `config/config.yml` matches the actual file location

### Issue: "Google hasn't verified this app"

**Solution:**
- This is normal for personal projects in "testing" mode
- Click "Advanced" → "Go to TAWA Email (unsafe)"
- For production use, submit app for verification (not required for personal use)

### Issue: "Access blocked: Authorization Error"

**Solution:**
- Ensure Gmail API is enabled in Google Cloud Console
- Check that your email is added to "Test users" in OAuth consent screen
- Verify you're using the correct Google account

### Issue: "Token expired" or "Invalid credentials"

**Solution:**
- Delete `token.pickle` file
- Re-run the application to trigger re-authentication
- Complete the OAuth flow again

### Issue: Email not sending

**Solution:**
1. Check Gmail API quotas in Google Cloud Console
2. Verify your Gmail account can send emails (not suspended)
3. Check the console output for specific error messages
4. Run `test_gmail_setup.py` to diagnose the issue

---

## Switching Back to Outlook

If you need to switch back to Outlook:

1. Edit `config/config.yml`:
   ```yaml
   email:
     provider: "outlook"  # Change from "gmail"
   ```

2. Restart TAWA

---

## Security Notes

### Credential Files

- **credentials.json**: Contains your OAuth client ID and secret
  - Keep this file secure
  - Do not commit to version control
  - Can be regenerated from Google Cloud Console if lost

- **token.pickle**: Contains your access and refresh tokens
  - Keep this file secure
  - Do not commit to version control
  - Can be regenerated by re-authenticating

### Best Practices

1. Add to `.gitignore`:
   ```
   credentials.json
   token.pickle
   ```

2. Use environment-specific configurations for different environments (ECQ, PRD)

3. Regularly review authorized apps in your Google Account:
   - Go to https://myaccount.google.com/permissions
   - Review and revoke access if needed

---

## API Quotas and Limits

Gmail API has generous quotas for sending:
- **Free tier**: 100 emails per day per user
- **Google Workspace**: Higher limits available

For TAWA's exception reporting use case, this is typically sufficient.

To check your quota usage:
1. Go to Google Cloud Console
2. Navigate to "APIs & Services" > "Dashboard"
3. Click on "Gmail API"
4. View quota usage

---

## FAQ

**Q: Can I use multiple Gmail accounts?**
A: Yes, but you need separate credentials and tokens for each account. Update `from_email` and use different `token_file` paths.

**Q: Will this work on other machines?**
A: Yes, copy both `credentials.json` and `token.pickle` to the new machine, or re-authenticate.

**Q: Can I use a Google Workspace (G Suite) account?**
A: Yes, the process is the same, but you may need admin approval for OAuth consent.

**Q: How long does the token last?**
A: Access tokens expire after 1 hour, but refresh tokens are long-lived and automatically renew access tokens.

---

## Support

If you encounter issues not covered in this guide:

1. Check the console output for specific error messages
2. Review Google Cloud Console audit logs
3. Verify all steps in this guide were completed
4. Check Gmail API documentation: https://developers.google.com/gmail/api

---

## Summary Checklist

- [ ] Created Google Cloud Project
- [ ] Enabled Gmail API
- [ ] Created OAuth 2.0 credentials (Desktop app)
- [ ] Downloaded credentials.json to `D:\File\AI\TAWA\credentials.json`
- [ ] Installed Google API Python packages
- [ ] Updated config.yml with provider="gmail"
- [ ] Ran test_gmail_setup.py successfully
- [ ] Completed OAuth authentication in browser
- [ ] Verified token.pickle was created
- [ ] Sent test email successfully
- [ ] TAWA can send emails via Gmail

**Congratulations!** Your Gmail integration is complete. 🎉

