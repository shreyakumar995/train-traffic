# Indian Railways Traffic Management System - Deployment Guide

## Overview

This guide provides comprehensive instructions for deploying the Indian Railways Traffic Management System in various environments, from development to production.

## System Requirements

### Minimum Requirements

- **CPU**: 4 cores, 2.4 GHz
- **RAM**: 8 GB
- **Storage**: 50 GB SSD
- **Network**: 100 Mbps bandwidth
- **OS**: Ubuntu 20.04 LTS, CentOS 8, or Windows Server 2019

### Recommended Requirements

- **CPU**: 8 cores, 3.0 GHz
- **RAM**: 16 GB
- **Storage**: 200 GB SSD
- **Network**: 1 Gbps bandwidth
- **OS**: Ubuntu 22.04 LTS

### Software Dependencies

- Python 3.9+
- PostgreSQL 13+
- Redis 6+
- Docker 20.10+
- Docker Compose 2.0+

## Installation Methods

### Method 1: Docker Deployment (Recommended)

#### Prerequisites

1. Install Docker and Docker Compose:
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install docker.io docker-compose

# CentOS/RHEL
sudo yum install docker docker-compose

# Start Docker service
sudo systemctl start docker
sudo systemctl enable docker
```

#### Deployment Steps

1. **Clone the repository:**
```bash
git clone https://github.com/your-org/railway-traffic-management.git
cd railway-traffic-management
```

2. **Create environment file:**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Build and start services:**
```bash
docker-compose up -d
```

4. **Initialize database:**
```bash
docker-compose exec api python -m src.database.init_db
```

5. **Verify deployment:**
```bash
# Check API health
curl http://localhost:8000/api/v1/health

# Check dashboard
curl http://localhost:8050
```

### Method 2: Manual Installation

#### Step 1: Install Python Dependencies

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Step 2: Install and Configure Database

**PostgreSQL Setup:**
```bash
# Install PostgreSQL
sudo apt install postgresql postgresql-contrib

# Create database and user
sudo -u postgres psql
CREATE DATABASE railway_traffic;
CREATE USER railway_user WITH PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE railway_traffic TO railway_user;
\q
```

**Redis Setup:**
```bash
# Install Redis
sudo apt install redis-server

# Start Redis service
sudo systemctl start redis-server
sudo systemctl enable redis-server
```

#### Step 3: Configure Environment

Create `.env` file:
```bash
# Database Configuration
DATABASE_URL=postgresql://railway_user:secure_password@localhost:5432/railway_traffic
REDIS_URL=redis://localhost:6379/0

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_SECRET_KEY=your-secret-key-here

# Dashboard Configuration
DASHBOARD_PORT=8050

# Security
JWT_SECRET_KEY=your-jwt-secret-key
ENCRYPTION_KEY=your-encryption-key

# Monitoring
LOG_LEVEL=INFO
AUDIT_LOG_ENABLED=true
PERFORMANCE_MONITORING=true
```

#### Step 4: Initialize Database

```bash
# Run database migrations
python -m src.database.migrate

# Initialize sample data
python -m src.database.seed_data
```

#### Step 5: Start Services

```bash
# Start API server
python -m src.main --mode api &

# Start dashboard
python -m src.main --mode dashboard &

# Or start both together
python -m src.main --mode full
```

## Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `DATABASE_URL` | PostgreSQL connection string | - | Yes |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` | Yes |
| `API_HOST` | API server host | `0.0.0.0` | No |
| `API_PORT` | API server port | `8000` | No |
| `DASHBOARD_PORT` | Dashboard port | `8050` | No |
| `JWT_SECRET_KEY` | JWT signing key | - | Yes |
| `ENCRYPTION_KEY` | Data encryption key | - | Yes |
| `LOG_LEVEL` | Logging level | `INFO` | No |
| `AUDIT_LOG_ENABLED` | Enable audit logging | `true` | No |
| `PERFORMANCE_MONITORING` | Enable performance monitoring | `true` | No |

### Database Configuration

**PostgreSQL Settings:**
```sql
-- Optimize for railway traffic workload
ALTER SYSTEM SET shared_buffers = '4GB';
ALTER SYSTEM SET effective_cache_size = '12GB';
ALTER SYSTEM SET maintenance_work_mem = '1GB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET effective_io_concurrency = 200;

-- Reload configuration
SELECT pg_reload_conf();
```

### Redis Configuration

**redis.conf:**
```conf
# Memory optimization
maxmemory 2gb
maxmemory-policy allkeys-lru

# Persistence
save 900 1
save 300 10
save 60 10000

# Network
tcp-keepalive 300
timeout 0
```

## Production Deployment

### High Availability Setup

#### Load Balancer Configuration (Nginx)

```nginx
upstream api_backend {
    server 10.0.1.10:8000;
    server 10.0.1.11:8000;
    server 10.0.1.12:8000;
}

upstream dashboard_backend {
    server 10.0.1.10:8050;
    server 10.0.1.11:8050;
    server 10.0.1.12:8050;
}

server {
    listen 80;
    server_name api.railway-system.com;
    
    location / {
        proxy_pass http://api_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 80;
    server_name dashboard.railway-system.com;
    
    location / {
        proxy_pass http://dashboard_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

#### Database Clustering

**Primary-Replica Setup:**
```bash
# On primary server
sudo -u postgres pg_basebackup -h primary-server -D /var/lib/postgresql/13/replica -U replicator -v -P -W

# Configure replica
echo "standby_mode = 'on'" >> /var/lib/postgresql/13/replica/recovery.conf
echo "primary_conninfo = 'host=primary-server port=5432 user=replicator'" >> /var/lib/postgresql/13/replica/recovery.conf
```

### Security Configuration

#### SSL/TLS Setup

```bash
# Generate SSL certificates
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

# Update Nginx configuration
server {
    listen 443 ssl;
    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
}
```

#### Firewall Configuration

```bash
# UFW (Ubuntu)
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw allow 8000/tcp  # API (internal)
sudo ufw allow 8050/tcp  # Dashboard (internal)
sudo ufw enable

# iptables (CentOS)
iptables -A INPUT -p tcp --dport 22 -j ACCEPT
iptables -A INPUT -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
iptables -A INPUT -p tcp --dport 8000 -j ACCEPT
iptables -A INPUT -p tcp --dport 8050 -j ACCEPT
```

### Monitoring and Logging

#### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'railway-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/api/v1/metrics'
    scrape_interval: 5s

  - job_name: 'railway-dashboard'
    static_configs:
      - targets: ['localhost:8050']
    metrics_path: '/metrics'
    scrape_interval: 15s
```

#### Grafana Dashboard

Import the provided Grafana dashboard configuration:
```bash
# Import dashboard
curl -X POST \
  http://admin:admin@localhost:3000/api/dashboards/db \
  -H 'Content-Type: application/json' \
  -d @grafana-dashboard.json
```

#### Log Aggregation (ELK Stack)

**Logstash Configuration:**
```ruby
input {
  file {
    path => "/var/log/railway-system/*.log"
    type => "railway-logs"
  }
}

filter {
  if [type] == "railway-logs" {
    grok {
      match => { "message" => "%{TIMESTAMP_ISO8601:timestamp} - %{WORD:logger} - %{LOGLEVEL:level} - %{GREEDYDATA:message}" }
    }
  }
}

output {
  elasticsearch {
    hosts => ["localhost:9200"]
    index => "railway-logs-%{+YYYY.MM.dd}"
  }
}
```

## Backup and Recovery

### Database Backup

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/backups/railway-system"
DATE=$(date +%Y%m%d_%H%M%S)

# Create backup directory
mkdir -p $BACKUP_DIR

# Backup PostgreSQL
pg_dump -h localhost -U railway_user railway_traffic > $BACKUP_DIR/db_backup_$DATE.sql

# Backup Redis
redis-cli --rdb $BACKUP_DIR/redis_backup_$DATE.rdb

# Compress backups
gzip $BACKUP_DIR/db_backup_$DATE.sql
gzip $BACKUP_DIR/redis_backup_$DATE.rdb

# Cleanup old backups (keep 30 days)
find $BACKUP_DIR -name "*.gz" -mtime +30 -delete
```

### Automated Backup with Cron

```bash
# Add to crontab
0 2 * * * /path/to/backup.sh
```

### Recovery Procedures

**Database Recovery:**
```bash
# Stop services
sudo systemctl stop railway-api
sudo systemctl stop railway-dashboard

# Restore database
gunzip -c /backups/railway-system/db_backup_20240115_020000.sql.gz | psql -h localhost -U railway_user railway_traffic

# Restore Redis
redis-cli --rdb /backups/railway-system/redis_backup_20240115_020000.rdb

# Start services
sudo systemctl start railway-api
sudo systemctl start railway-dashboard
```

## Performance Tuning

### Application Optimization

**Python Performance:**
```python
# Use connection pooling
from sqlalchemy.pool import QueuePool

engine = create_engine(
    DATABASE_URL,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=30,
    pool_pre_ping=True
)

# Enable Redis caching
import redis
redis_client = redis.Redis(
    host='localhost',
    port=6379,
    db=0,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5
)
```

### System Optimization

**Kernel Parameters:**
```bash
# /etc/sysctl.conf
net.core.somaxconn = 65535
net.core.netdev_max_backlog = 5000
net.ipv4.tcp_max_syn_backlog = 65535
net.ipv4.tcp_fin_timeout = 10
net.ipv4.tcp_tw_reuse = 1
vm.swappiness = 10
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Errors

**Symptoms:**
- API returns 500 errors
- "Connection refused" in logs

**Solutions:**
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Check connection
psql -h localhost -U railway_user -d railway_traffic

# Restart PostgreSQL
sudo systemctl restart postgresql
```

#### 2. High Memory Usage

**Symptoms:**
- System becomes slow
- Out of memory errors

**Solutions:**
```bash
# Check memory usage
free -h
ps aux --sort=-%mem | head

# Restart services
sudo systemctl restart railway-api
sudo systemctl restart railway-dashboard
```

#### 3. API Timeout Issues

**Symptoms:**
- Slow API responses
- Timeout errors

**Solutions:**
```bash
# Check system load
uptime
top

# Optimize database queries
# Add database indexes
# Increase connection pool size
```

### Log Analysis

**View Application Logs:**
```bash
# API logs
tail -f /var/log/railway-system/api.log

# Dashboard logs
tail -f /var/log/railway-system/dashboard.log

# System logs
journalctl -u railway-api -f
journalctl -u railway-dashboard -f
```

**Error Pattern Analysis:**
```bash
# Find error patterns
grep "ERROR" /var/log/railway-system/*.log | sort | uniq -c | sort -nr

# Monitor real-time errors
tail -f /var/log/railway-system/*.log | grep "ERROR"
```

## Maintenance

### Regular Maintenance Tasks

#### Daily
- Monitor system health
- Check backup status
- Review error logs

#### Weekly
- Update system packages
- Clean up old logs
- Review performance metrics

#### Monthly
- Security updates
- Database maintenance
- Capacity planning review

### Update Procedures

```bash
# 1. Backup current system
./backup.sh

# 2. Pull latest code
git pull origin main

# 3. Update dependencies
pip install -r requirements.txt

# 4. Run database migrations
python -m src.database.migrate

# 5. Restart services
sudo systemctl restart railway-api
sudo systemctl restart railway-dashboard

# 6. Verify deployment
curl http://localhost:8000/api/v1/health
```

## Support

For deployment support:
- Email: deploy@railway-system.com
- Documentation: https://docs.railway-system.com
- Issue Tracker: https://github.com/your-org/railway-traffic-management/issues

