# 🚀 Quick Start Guide

## Prerequisites Setup

Before deploying TAWA, ensure you have:

- **Python 3.8+** installed
- **Node.js 16+** installed  
- **MongoDB** (local installation or [MongoDB Atlas](https://www.mongodb.com/atlas) cloud account)
- **Google Cloud Account** with [Generative AI API](https://console.cloud.google.com/) enabled

## 🏃‍♂️ One-Command Setup

### Linux/macOS
```bash
git clone <your-repo-url>
cd TAWA-main
chmod +x setup.sh scripts/*.sh
./setup.sh
```

### Windows
```cmd
git clone <your-repo-url>
cd TAWA-main
setup.bat
```

## ⚙️ Configuration

1. **Edit `.env` file** with your credentials:
   ```bash
   # Required: Get from Google Cloud Console
   GOOGLE_API_KEY=your_actual_api_key_here
   
   # Required: MongoDB connection
   MONGO_URL=mongodb://localhost:27017/
   # OR for MongoDB Atlas:
   # MONGO_URL=mongodb+srv://username:password@cluster.mongodb.net/
   
   DATABASE_NAME=tawa_workflow_system
   API_MODE=database
   ```

2. **Start MongoDB** (if using local installation):
   ```bash
   # Linux/macOS
   sudo systemctl start mongod
   
   # Windows (if installed as service)
   net start MongoDB
   ```

## 🎯 Start the System

### Production Mode
```bash
# Linux/macOS
./scripts/start.sh

# Windows
scripts\\start.bat
```

### Development Mode (with mock API)
```bash
# Linux/macOS
./scripts/dev.sh

# Windows - edit .env to set API_MODE=mock, then use start.bat
```

## 🌐 Access the Application

- **Frontend UI**: http://localhost:3000
- **Backend API**: http://localhost:8000/docs (Swagger documentation)

## 📁 Usage Workflow

1. **Add PDFs**: Drop PDF files into `input_pdfs/` folder
2. **Automatic Processing**: System processes them automatically
3. **Review Results**: Use web interface at http://localhost:3000 to review and correct OCR results
4. **Export Data**: Download corrected data in Excel format

## 🛠️ Management Commands

```bash
# Check system status
./scripts/check-status.sh    # Linux/macOS

# View logs
./scripts/logs.sh           # Linux/macOS

# Stop system
./scripts/stop.sh           # Linux/macOS
scripts\\stop.bat            # Windows
```

## 🆘 Troubleshooting

### Quick Path Test (No Setup Required)
```bash
# Test if paths are configured correctly
python tests/test_paths.py
```

| Issue | Solution |
|-------|----------|
| "GOOGLE_API_KEY not found" | Edit `.env` file with your actual API key |
| MongoDB connection fails | Check MongoDB is running: `systemctl status mongod` |
| Port 3000/8000 already in use | Change ports in `.env` file or stop conflicting services |
| "Module not found" errors | Run setup script again: `./setup.sh` |
| PDFs not processing | Check `form_recognizer.py` is running |
| Path errors | Run `python tests/test_paths.py` to verify configuration |

## 📞 Need Help?

- 📖 [Full Documentation](README.md)
- 🔧 [Development Guide](docs/DEVELOPMENT_GUIDE.md)
- 🚀 [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- 🐛 [Troubleshooting](docs/TROUBLESHOOTING.md)