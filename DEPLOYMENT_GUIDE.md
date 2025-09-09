# HFT Trading System - Deployment Guide

## Overview

This guide provides comprehensive instructions for deploying the HFT Trading System to production environments. The system consists of a Next.js frontend and FastAPI backend with PostgreSQL database.

## Prerequisites

### System Requirements
- **Node.js**: 18.0.0 or higher
- **Python**: 3.11 or higher
- **PostgreSQL**: 14.0 or higher
- **Redis**: 6.0 or higher (optional, for caching)
- **Nginx**: 1.20 or higher (for reverse proxy)

### Development Tools
- **Git**: For version control
- **Docker**: For containerized deployment
- **PM2**: For process management (optional)

## Environment Setup

### 1. Clone Repository
```bash
git clone <repository-url>
cd hft-trading-system
```

### 2. Environment Variables

Create environment files for each environment:

#### Frontend Environment (`.env.local`)
```bash
# API Configuration
NEXT_PUBLIC_API_URL=https://api.yourdomain.com/api/v1
NEXT_PUBLIC_WS_URL=wss://ws.yourdomain.com

# Application Configuration
NEXT_PUBLIC_APP_NAME="HFT Trading System"
NEXT_PUBLIC_APP_VERSION=1.0.0

# Analytics (Optional)
NEXT_PUBLIC_ANALYTICS_ID=your-analytics-id
NEXT_PUBLIC_SENTRY_DSN=your-sentry-dsn

# Environment
NODE_ENV=production
```

#### Backend Environment (`.env`)
```bash
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/hft_trading
REDIS_URL=redis://localhost:6379/0

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
SECRET_KEY=your-super-secret-key-here

# CORS Configuration
ALLOWED_ORIGINS=["https://yourdomain.com"]

# External APIs
BINANCE_API_KEY=your-binance-api-key
BINANCE_SECRET_KEY=your-binance-secret-key
COINBASE_API_KEY=your-coinbase-api-key
COINBASE_SECRET_KEY=your-coinbase-secret-key

# Environment
ENVIRONMENT=production
DEBUG=false
```

## Database Setup

### 1. PostgreSQL Installation
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install postgresql postgresql-contrib

# CentOS/RHEL
sudo yum install postgresql-server postgresql-contrib
sudo postgresql-setup initdb
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### 2. Database Configuration
```bash
# Connect to PostgreSQL
sudo -u postgres psql

# Create database and user
CREATE DATABASE hft_trading;
CREATE USER hft_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE hft_trading TO hft_user;
\q
```

### 3. Database Migration
```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
```

## Backend Deployment

### 1. Install Dependencies
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Production Server Setup

#### Using Gunicorn + Uvicorn
```bash
# Install production server
pip install gunicorn uvicorn[standard]

# Create systemd service file
sudo nano /etc/systemd/system/hft-backend.service
```

#### Service Configuration (`/etc/systemd/system/hft-backend.service`)
```ini
[Unit]
Description=HFT Trading System Backend
After=network.target

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/path/to/hft-trading-system/backend
Environment=PATH=/path/to/hft-trading-system/backend/venv/bin
EnvironmentFile=/path/to/hft-trading-system/backend/.env
ExecStart=/path/to/hft-trading-system/backend/venv/bin/gunicorn -k uvicorn.workers.UvicornWorker -c gunicorn.conf.py app.main:app
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

#### Gunicorn Configuration (`gunicorn.conf.py`)
```python
import multiprocessing

# Server socket
bind = "127.0.0.1:8000"
backlog = 2048

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 50

# Logging
accesslog = "/var/log/hft-backend/access.log"
errorlog = "/var/log/hft-backend/error.log"
loglevel = "info"

# Process naming
proc_name = "hft-backend"

# Server mechanics
daemon = False
pidfile = "/var/run/hft-backend.pid"
user = "www-data"
group = "www-data"
tmp_upload_dir = None

# SSL (if terminating SSL at application level)
# keyfile = "/path/to/ssl/key.pem"
# certfile = "/path/to/ssl/cert.pem"
```

### 3. Start Backend Service
```bash
# Create log directory
sudo mkdir -p /var/log/hft-backend
sudo chown www-data:www-data /var/log/hft-backend

# Enable and start service
sudo systemctl enable hft-backend
sudo systemctl start hft-backend
sudo systemctl status hft-backend
```

## Frontend Deployment

### 1. Install Dependencies
```bash
cd frontend
npm install
```

### 2. Build Application
```bash
# Production build
npm run build

# Verify build
npm run start
```

### 3. Production Server Setup

#### Using PM2
```bash
# Install PM2 globally
npm install -g pm2

# Create PM2 ecosystem file
nano ecosystem.config.js
```

#### PM2 Configuration (`ecosystem.config.js`)
```javascript
module.exports = {
  apps: [{
    name: 'hft-frontend',
    script: 'npm',
    args: 'start',
    cwd: '/path/to/hft-trading-system/frontend',
    instances: 'max',
    exec_mode: 'cluster',
    env: {
      NODE_ENV: 'production',
      PORT: 3000
    },
    error_file: '/var/log/hft-frontend/error.log',
    out_file: '/var/log/hft-frontend/out.log',
    log_file: '/var/log/hft-frontend/combined.log',
    time: true
  }]
};
```

#### Start Frontend with PM2
```bash
# Create log directory
sudo mkdir -p /var/log/hft-frontend
sudo chown $USER:$USER /var/log/hft-frontend

# Start application
pm2 start ecosystem.config.js
pm2 save
pm2 startup
```

## Nginx Configuration

### 1. Install Nginx
```bash
# Ubuntu/Debian
sudo apt install nginx

# CentOS/RHEL
sudo yum install nginx
```

### 2. SSL Certificate Setup
```bash
# Using Let's Encrypt
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com -d api.yourdomain.com -d ws.yourdomain.com
```

### 3. Nginx Configuration (`/etc/nginx/sites-available/hft-trading`)
```nginx
# Rate limiting
limit_req_zone $binary_remote_addr zone=api:10m rate=100r/m;
limit_req_zone $binary_remote_addr zone=ws:10m rate=50r/m;

# Frontend
server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains";
    
    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
}

# API Backend
server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    location / {
        limit_req zone=api burst=20 nodelay;
        
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

# WebSocket
server {
    listen 443 ssl http2;
    server_name ws.yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    location / {
        limit_req zone=ws burst=10 nodelay;
        
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 86400;
    }
}

# HTTP to HTTPS redirect
server {
    listen 80;
    server_name yourdomain.com api.yourdomain.com ws.yourdomain.com;
    return 301 https://$server_name$request_uri;
}
```

### 4. Enable Nginx Configuration
```bash
sudo ln -s /etc/nginx/sites-available/hft-trading /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Docker Deployment (Alternative)

### 1. Frontend Dockerfile
```dockerfile
FROM node:18-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
RUN npm run build

FROM node:18-alpine AS runner
WORKDIR /app
ENV NODE_ENV production
RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs
COPY --from=builder /app/public ./public
COPY --from=builder --chown=nextjs:nodejs /app/.next/standalone ./
COPY --from=builder --chown=nextjs:nodejs /app/.next/static ./.next/static
USER nextjs
EXPOSE 3000
ENV PORT 3000
CMD ["node", "server.js"]
```

### 2. Backend Dockerfile
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["gunicorn", "-k", "uvicorn.workers.UvicornWorker", "-c", "gunicorn.conf.py", "app.main:app"]
```

### 3. Docker Compose
```yaml
version: '3.8'
services:
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=production
    depends_on:
      - backend

  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/hft_trading
    depends_on:
      - db

  db:
    image: postgres:14
    environment:
      - POSTGRES_DB=hft_trading
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

## Monitoring & Maintenance

### 1. Health Checks
```bash
# Backend health check
curl -f http://localhost:8000/hft/system/status || exit 1

# Frontend health check
curl -f http://localhost:3000/api/health || exit 1
```

### 2. Log Monitoring
```bash
# Backend logs
sudo journalctl -u hft-backend -f

# Frontend logs
pm2 logs hft-frontend

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log
```

### 3. Performance Monitoring
```bash
# System resources
htop
iostat -x 1
netstat -tuln

# Application metrics
curl http://localhost:8000/hft/system/status
```

## Security Considerations

### 1. Firewall Configuration
```bash
# UFW (Ubuntu)
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# Deny direct access to application ports
sudo ufw deny 3000
sudo ufw deny 8000
```

### 2. SSL/TLS Configuration
- Use strong SSL ciphers
- Enable HSTS headers
- Implement certificate pinning
- Regular certificate renewal

### 3. Database Security
- Use strong passwords
- Enable SSL connections
- Regular security updates
- Database access restrictions

## Backup & Recovery

### 1. Database Backup
```bash
# Daily backup script
#!/bin/bash
pg_dump -h localhost -U hft_user hft_trading | gzip > /backups/hft_trading_$(date +%Y%m%d).sql.gz

# Retention policy (keep 30 days)
find /backups -name "hft_trading_*.sql.gz" -mtime +30 -delete
```

### 2. Application Backup
```bash
# Backup application files
tar -czf /backups/hft_app_$(date +%Y%m%d).tar.gz /path/to/hft-trading-system
```

### 3. Recovery Procedures
```bash
# Database recovery
gunzip -c /backups/hft_trading_20240101.sql.gz | psql -h localhost -U hft_user hft_trading

# Application recovery
tar -xzf /backups/hft_app_20240101.tar.gz -C /
```

## Troubleshooting

### Common Issues
1. **Port conflicts**: Check if ports 3000/8000 are available
2. **Database connection**: Verify PostgreSQL is running and accessible
3. **SSL certificate**: Ensure certificates are valid and not expired
4. **Memory issues**: Monitor application memory usage
5. **WebSocket connections**: Check firewall and proxy settings

### Performance Optimization
1. **Database indexing**: Ensure proper indexes on frequently queried columns
2. **Connection pooling**: Configure appropriate connection pool sizes
3. **Caching**: Implement Redis caching for frequently accessed data
4. **CDN**: Use CDN for static assets
5. **Compression**: Enable gzip compression in Nginx

## Conclusion

This deployment guide provides a comprehensive approach to deploying the HFT Trading System in production environments. Follow the security best practices and monitoring procedures to ensure reliable operation of your trading system.
