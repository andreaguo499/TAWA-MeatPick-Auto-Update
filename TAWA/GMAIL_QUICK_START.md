# Gmail Integration Quick Start

## 🚀 Quick Setup (5 minutes)

### 1. Google Cloud Setup
```
1. Visit: https://console.cloud.google.com/
2. Create new project: "TAWA Email"
3. Enable Gmail API (APIs & Services > Library)
4. Create OAuth 2.0 credentials (Desktop app)
5. Download credentials.json → D:\File\AI\TAWA\credentials.json
```

### 2. Install Packages
```powershell
pip install -r requirements.txt
```

### 3. Test Setup
```powershell
python test_gmail_setup.py
```
- Browser will open → Sign in → Grant permissions
- Send test email to verify

### 4. Run TAWA
```powershell
python src/orchestrator_legacy/main.py
```

---

## 📋 Configuration (config/config.yml)

```yaml
email:
  enabled: true
  provider: "gmail"  # ← Set to "gmail"
  from_email: "your-email@gmail.com"
  
  gmail:
    credentials_file: "D:/File/AI/TAWA/credentials.json"
    token_file: "D:/File/AI/TAWA/token.pickle"
```

---

## 🔧 Troubleshooting

| Problem | Solution |
|---------|----------|
| "Credentials not found" | Verify credentials.json exists at specified path |
| "App not verified" warning | Click Advanced → Continue (normal for testing) |
| Token expired | Delete token.pickle and re-authenticate |
| Email not sending | Run test_gmail_setup.py to diagnose |

---

## 🔄 Switch Back to Outlook

```yaml
email:
  provider: "outlook"  # Change from "gmail"
```

---

## 📚 Full Documentation

See `GMAIL_SETUP_GUIDE.md` for complete step-by-step instructions.

---

## ✅ Files Created

- `credentials.json` - OAuth client credentials (from Google Cloud)
- `token.pickle` - Access token (auto-generated on first auth)

**⚠️ Keep these files secure! Do not commit to git.**

