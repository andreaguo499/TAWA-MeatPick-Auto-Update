# 🚀 TAWA Deployment Guide

This guide covers deploying TAWA in various environments, from development to production.

## 📋 Table of Contents

- [Local Development](#local-development)
- [Production Deployment](#production-deployment)
- [Docker Deployment](#docker-deployment)
- [Cloud Deployment](#cloud-deployment)
- [Environment Configuration](#environment-configuration)
- [Security Considerations](#security-considerations)

## 🛠️ Local Development

### Quick Setup
```bash
# Clone and setup
git clone <repo-url>
cd TAWA-main
./setup.sh  # Linux/macOS
# OR
setup.bat   # Windows

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Start development mode
./scripts/dev.sh  # Uses mock API, hot reload
```

### Development Mode Features
- Mock API mode (no real Gemini API calls)
- Hot reload for frontend changes
- Debug logging enabled
- Automatic restart on file changes

## 🏭 Production Deployment

### System Requirements

**Minimum:**
- CPU: 2 cores
- RAM: 4GB
- Storage: 20GB SSD
- Network: Stable internet for API calls

**Recommended:**
- CPU: 4+ cores
- RAM: 8GB+
- Storage: 50GB+ SSD
- Network: High-speed connection

### Production Setup Steps

1. **Prepare Production Server**
   ```bash
   # Update system
   sudo apt update && sudo apt upgrade -y
   
   # Install dependencies
   sudo apt install python3 python3-pip nodejs npm mongodb-server
   
   # Install PM2 for process management
   sudo npm install -g pm2
   ```

2. **Clone and Setup Application**
   ```bash
   git clone <repo-url>
   cd TAWA-main
   ./setup.sh
   ```

3. **Configure Production Environment**
   ```bash
   # Copy production template
   cp .env.example .env
   
   # Edit with production values
   nano .env
   ```

   **Production .env example:**
   ```bash
   # Production API settings
   GOOGLE_API_KEY=your_production_api_key
   
   # Production MongoDB (consider MongoDB Atlas)
   MONGO_URL=mongodb+srv://username:password@cluster.mongodb.net/
   DATABASE_NAME=tawa_production
   
   # Production mode
   API_MODE=database
   LOG_LEVEL=INFO
   
   # Security
   CORS_ORIGINS=https://yourdomain.com
   USE_HTTPS=true
   ```

4. **Setup Process Management**
   ```bash
   # Create PM2 ecosystem file
   cat > ecosystem.config.js << EOF
   module.exports = {
     apps: [
       {
         name: 'tawa-api',
         script: 'run_api.py',
         interpreter: '.venv/bin/python',
         cwd: '/path/to/TAWA-main',
         env: {
           NODE_ENV: 'production'
         }
       },
       {
         name: 'tawa-recognizer',
         script: 'form_recognizer.py',
         interpreter: '.venv/bin/python',
         cwd: '/path/to/TAWA-main'
       }
     ]
   };
   EOF
   
   # Start services
   pm2 start ecosystem.config.js
   pm2 save
   pm2 startup
   ```

### Web Server Setup (Nginx)

```nginx
# /etc/nginx/sites-available/tawa
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /path/to/certificate.crt;
    ssl_certificate_key /path/to/private.key;
    
    # Frontend (React build)
    location / {
        root /path/to/TAWA-main/frontend/build;
        try_files $uri $uri/ /index.html;
    }
    
    # Backend API
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 🐳 Docker Deployment

### Dockerfile
```dockerfile
# Create Dockerfile
FROM python:3.9-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python deps
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy frontend and build
COPY frontend/package*.json ./frontend/
RUN cd frontend && npm install
COPY frontend/ ./frontend/
RUN cd frontend && npm run build

# Copy application
COPY . .

# Create required directories
RUN mkdir -p input_pdfs/processed gemini_output logs

# Expose ports
EXPOSE 8000

# Start command
CMD ["python", "run_api.py"]
```

### Docker Compose
```yaml
# docker-compose.yml
version: '3.8'

services:
  mongodb:
    image: mongo:5.0
    container_name: tawa-mongo
    restart: unless-stopped
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db
    environment:
      MONGO_INITDB_DATABASE: tawa_workflow_system

  tawa-api:
    build: .
    container_name: tawa-api
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      - MONGO_URL=mongodb://mongodb:27017/
      - DATABASE_NAME=tawa_workflow_system
    volumes:
      - ./input_pdfs:/app/input_pdfs
      - ./gemini_output:/app/gemini_output
      - ./logs:/app/logs
    depends_on:
      - mongodb
    env_file:
      - .env

  tawa-recognizer:
    build: .
    container_name: tawa-recognizer
    restart: unless-stopped
    command: python form_recognizer.py
    volumes:
      - ./input_pdfs:/app/input_pdfs
      - ./gemini_output:/app/gemini_output
    depends_on:
      - mongodb
      - tawa-api
    env_file:
      - .env

volumes:
  mongodb_data:
```

## ☁️ Cloud Deployment

### AWS Deployment

**Using EC2:**
1. Launch EC2 instance (Ubuntu 20.04+)
2. Install Docker and Docker Compose
3. Clone repository and deploy with Docker Compose
4. Use RDS for MongoDB or MongoDB Atlas
5. Setup Application Load Balancer
6. Configure SSL with AWS Certificate Manager

**Using ECS:**
1. Create ECS cluster
2. Build and push Docker images to ECR
3. Create task definitions
4. Deploy services with auto-scaling

### Google Cloud Deployment

**Using Compute Engine:**
```bash
# Create VM instance
gcloud compute instances create tawa-server \
    --image-family=ubuntu-2004-lts \
    --image-project=ubuntu-os-cloud \
    --machine-type=e2-standard-2 \
    --zone=us-central1-a

# Setup firewall rules
gcloud compute firewall-rules create allow-tawa \
    --allow tcp:80,tcp:443,tcp:8000 \
    --source-ranges 0.0.0.0/0
```

### MongoDB Atlas Setup

1. Create cluster at https://cloud.mongodb.com/
2. Configure network access (whitelist IPs)
3. Create database user
4. Get connection string
5. Update `.env` with Atlas connection string

## 🔒 Security Considerations

### API Security
- Keep Google API keys secure and rotate regularly
- Use environment variables, never commit keys to code
- Implement rate limiting for API endpoints
- Use HTTPS in production

### Database Security
- Enable MongoDB authentication
- Use strong passwords
- Regularly backup database
- Monitor access logs

### Server Security
```bash
# Setup firewall
sudo ufw enable
sudo ufw allow ssh
sudo ufw allow 80
sudo ufw allow 443

# Security updates
sudo apt update && sudo apt upgrade -y

# Setup fail2ban
sudo apt install fail2ban
```

### Application Security
- Validate all file uploads
- Sanitize PDF processing inputs
- Implement proper CORS settings
- Use secure session management

## 📊 Monitoring & Maintenance

### Health Checks
```bash
# API health check
curl http://localhost:8000/health

# MongoDB connection check
mongosh --eval "db.adminCommand('ping')"

# Process monitoring
pm2 status
```

### Log Management
```bash
# View application logs
pm2 logs
tail -f logs/backend.log

# Log rotation setup
sudo nano /etc/logrotate.d/tawa
```

### Backup Strategy
```bash
# Database backup
mongodump --db tawa_workflow_system --out /backup/$(date +%Y%m%d)

# Application backup
tar -czf /backup/tawa-app-$(date +%Y%m%d).tar.gz /path/to/TAWA-main
```

## 🔧 Troubleshooting Production Issues

### Common Issues

**Service Won't Start:**
```bash
# Check logs
pm2 logs tawa-api
pm2 logs tawa-recognizer

# Check environment
env | grep TAWA

# Test configuration
python -c "from config.database import db_config; print(db_config.connect())"
```

**High Memory Usage:**
```bash
# Monitor resources
htop
df -h

# Check PM2 status
pm2 monit

# Restart services if needed
pm2 restart all
```

**Database Connection Issues:**
```bash
# Test MongoDB connection
mongosh "$MONGO_URL"

# Check network connectivity
telnet <mongo-host> 27017
```