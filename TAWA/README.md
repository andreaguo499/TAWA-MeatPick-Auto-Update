## Gmail Sample Authentication Setup

Follow these steps to configure OAuth so the `gmail_sample.py` script can access your Gmail account:

1. **Create a Google Cloud project**
   - Visit [console.cloud.google.com](https://console.cloud.google.com).
   - Click the project selector (top-left) and choose **New Project**. Give it a name and create it.

2. **Enable the Gmail API**
   - With the project selected, open **APIs & Services → Enabled APIs & services**.
   - Click **+ ENABLE APIS AND SERVICES**, search for “Gmail API”, and enable it.

3. **Configure the OAuth consent screen**
   - Go to **APIs & Services → OAuth consent screen**.
   - Choose **External** user type (unless you are on a Workspace domain with internal users).
   - Fill in the required app information.
   - Under **Scopes**, add the Gmail API scopes:
     - `https://www.googleapis.com/auth/gmail.modify`
     - `https://www.googleapis.com/auth/gmail.send`
   - Under **Test users**, add the Google accounts that will sign in while the app remains in testing.
   - Save the consent configuration.

4. **Create OAuth client credentials**
   - Navigate to **APIs & Services → Credentials → Create credentials → OAuth client ID**.
   - Select **Desktop app** for the application type.
   - Name the client and click **Create**, then **Download JSON**.
   - Save the file as `credentials.json` in the project directory (same folder as `gmail_sample.py`).

5. **Install Python dependencies**
   ```bash
   pip install google-auth google-auth-oauthlib google-api-python-client
   ```

6. **Run the sample script**
   ```bash
   # Fetch unread PDF attachments
   python gmail_sample.py

   # Or send a test email
   python gmail_sample.py --send-to someone@example.com --subject "Hi" --body "Test"
   ```
   - The first run launches a browser window to complete Google’s OAuth flow.
   - After approval, the script writes a refresh token to `token.json` so subsequent runs can authenticate silently.
   - If the token ever becomes invalid (for example, you revoke access), delete `token.json` and run the script again to re-authorize.

