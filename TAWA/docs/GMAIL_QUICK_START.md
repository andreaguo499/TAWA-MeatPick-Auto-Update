# Gmail Integration - Quick Start Guide

## TL;DR - Get Started in 5 Minutes

You already have `credentials.json` ✅. Follow these steps:

### 1. Install Dependencies (1 minute)

```bash
pip install -r requirements.txt
```

This installs:
- `google-auth`
- `google-auth-oauthlib`
- `google-api-python-client`

### 2. Verify Configuration (30 seconds)

Check `config/config.yml` - should already be set to:

```yaml
email:
  enabled: true
  provider: "gmail"
  gmail_credentials: "credentials.json"
  gmail_token: "token.json"
```

### 3. Test Gmail Setup (1 minute)

```bash
python test_gmail_integration.py --to your.email@example.com
```

**What happens:**
- Browser opens for Google OAuth login
- You authorize the app
- Test email is sent
- `token.json` is created (saved for future use)

### 4. Run TAWA (Normal Operation)

```bash
python main.py
```

or

```bash
python src/orchestrator_legacy/main.py
```

That's it! 🎉

## What Changed?

### Files Modified
- ✅ `requirements.txt` - Added Google Auth libraries
- ✅ `config/config.yml` - Added Gmail configuration
- ✅ `src/orchestrator_legacy/main.py` - Integrated Gmail support

### Files Created
- ✅ `src/utils/gmail_email.py` - Gmail email utility
- ✅ `test_gmail_integration.py` - Test script
- ✅ `docs/GMAIL_SETUP_GUIDE.md` - Full documentation
- ✅ `.gitignore` - Protects credentials

### Auto-Generated Files (Don't Commit!)
- `token.json` - Created after first OAuth authentication
- Contains your access/refresh tokens

## First-Time OAuth Flow

When you run TAWA or the test script for the first time:

1. **Browser Opens** → Google login page
2. **Sign In** → Use your Gmail account
3. **Grant Permission** → Allow app to send emails
4. **Done!** → `token.json` created

**Future runs:** Automatic (no browser needed)

## Configuration Options

### Gmail (Recommended)
```yaml
email:
  provider: "gmail"
  gmail_credentials: "credentials.json"
  gmail_token: "token.json"
```

### Outlook (Legacy)
```yaml
email:
  provider: "outlook"
  from_addr: "Andrea.guo@hand-usa.com"
```

## Common Issues

### Issue: Browser doesn't open
**Fix:** Run manually:
```bash
python gmail_sample.py --send-to test@example.com
```

### Issue: "credentials.json not found"
**Fix:** Verify file location:
```bash
dir credentials.json  # Windows
ls credentials.json   # Linux/Mac
```

Should be at: `D:\File\AI\TAWA\credentials.json`

### Issue: "Access blocked"
**Fix:** Add your email as test user in [Google Cloud Console](https://console.cloud.google.com)
- APIs & Services → OAuth consent screen → Test users

### Issue: Token expired
**Fix:** Delete and re-authenticate:
```bash
del token.json
python test_gmail_integration.py
```

## Testing Commands

### Basic Test
```bash
python test_gmail_integration.py
```

### Custom Recipient
```bash
python test_gmail_integration.py --to myemail@example.com
```

### Skip Authentication (if already done)
```bash
python test_gmail_integration.py --skip-auth
```

### Quick Gmail Sample Test
```bash
python gmail_sample.py --send-to test@example.com --subject "Test" --body "Hello"
```

## Security Notes

🔒 **Never commit these files:**
- `credentials.json` - OAuth client credentials
- `token.json` - Your access tokens

✅ **Already protected in `.gitignore`**

## Email Sending Flow

```
TAWA Process
    ↓
Exception Report Generated
    ↓
Email Config Check (email.enabled = true)
    ↓
Provider = Gmail?
    ↓
Load credentials.json
    ↓
Check token.json (exists?)
    ├─ Yes → Use existing token
    └─ No → OAuth flow → Create token.json
    ↓
Send Email + Attachment
    ↓
Log Success/Failure
```

## Multiple Recipients

```yaml
# Single recipient
to_addrs: "user@example.com"

# Multiple recipients (list)
to_addrs:
  - "user1@example.com"
  - "user2@example.com"

# Multiple recipients (string)
to_addrs: "user1@example.com, user2@example.com"

# With CC
cc_addrs:
  - "manager@example.com"
```

## Files Location Reference

```
D:\File\AI\TAWA\
├── credentials.json          ← You have this ✅
├── token.json               ← Created after OAuth ⏳
├── config/
│   └── config.yml           ← Email settings
├── src/
│   ├── utils/
│   │   └── gmail_email.py   ← Gmail integration
│   └── orchestrator_legacy/
│       └── main.py          ← Updated for Gmail
├── docs/
│   ├── GMAIL_SETUP_GUIDE.md ← Full docs
│   └── GMAIL_QUICK_START.md ← This file
└── test_gmail_integration.py ← Test script
```

## Next Steps After Setup

1. ✅ Test email sending
2. ✅ Verify attachment works
3. ✅ Run TAWA in dry-run mode
4. ✅ Check email receipt
5. ✅ Configure production recipients
6. ✅ Run TAWA in production mode

## Getting Help

- 📖 Full docs: `docs/GMAIL_SETUP_GUIDE.md`
- 🧪 Test script: `python test_gmail_integration.py --help`
- 📧 Sample script: `python gmail_sample.py --help`
- 🔍 Error logs: Check console output

## Summary Checklist

- [ ] `credentials.json` exists at project root
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Config updated (`email.provider = "gmail"`)
- [ ] Test passed (`python test_gmail_integration.py`)
- [ ] OAuth completed (`token.json` created)
- [ ] TAWA runs successfully
- [ ] Email received with attachment

---

**Questions?** See `docs/GMAIL_SETUP_GUIDE.md` for detailed troubleshooting.

**Last Updated:** October 10, 2025



