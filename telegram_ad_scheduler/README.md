# Telegram Advertisement Scheduler (Production-Ready)

A professional-grade Telegram campaign scheduler built with Python 3.12, FastAPI, Telethon (MTProto), Aiogram 3.x, Celery, Redis, and PostgreSQL. 

The application allows users to connect their own Telegram accounts via MTProto, discover joined groups/channels, verify send-message capabilities without requiring group administrator access, and automate secure posting intervals while enforcing slow modes and anti-spam limits.

---

## Technical Stack & Architecture

- **Control Interface**: Aiogram 3.x (used ONLY as the user control panel - advertisements are NEVER sent via the bot token).
- **MTProto Engine**: Telethon (used to authenticate accounts, fetch dialogs, verify permissions, and post/copy/forward messages).
- **Backend APIs**: FastAPI (serving secure Web Authorization and Dashboard templates).
- **Database**: PostgreSQL with SQLAlchemy 2.0 Async ORM.
- **Task Broker**: Redis for locks, task queueing, and transient caching.
- **Background Engine**: Celery + Celery Beat for high-performance scheduling and idempotent deliveries.
- **Frontend Interactivity**: Jinja2 Templates + Tailwind CSS + HTMX.

---

## Key Features & Security Design

1. **Secure Session Encryption**: Telegram string sessions are encrypted using **AES-256-GCM** (via Cryptography Fernet) prior to database storage. Decryption occurs exclusively in-memory during delivery windows.
2. **Anti-Phishing/Anti-Leakage**: OTPs and 2FA passwords are never logged, cached, or persisted on disk. 
3. **Idempotent Dispatch**: PostgreSQL row locks (`SELECT FOR UPDATE SKIP LOCKED`) combined with Redis distributed locks prevent duplicate delivery attempts under all circumstances.
4. **Group-Independent Permissions**: Discovers groups where the account can post, detects slow-mode timers, and handles restricted states without needing administrative privileges in target chats.

---

## Project Structure

```
telegram_ad_scheduler/
├── alembic.ini                  # Migration engine setup
├── Dockerfile                   # Consolidated multi-role Docker image
├── docker-compose.yml           # Orchestration file
├── nginx.conf                   # Reverse proxy config
├── pyproject.toml               # Poetry dependency manager
├── README.md                    # This instruction documentation
├── app/
│   ├── __init__.py
│   ├── main.py                  # Server boots
│   ├── config.py                # Settings configuration via Pydantic v2
│   ├── enums.py                 # System state definitions
│   ├── api/                     # FastAPI Dashboard and API endpoints
│   ├── bot/                     # Aiogram control interface
│   ├── core/                    # Security, encryption, rate limits
│   ├── database/                # Database models and engines
│   ├── telegram/                # Telethon client pool, permissions, sender
│   ├── tasks/                   # Celery & Celery Beat dispatch tasks
│   └── services/                # Business services (notifications, cleanup)
├── tests/                       # Complete Pytest suite with mock objects
└── scripts/                     # Operational shells (backup, restore)
```

---

## ⚡ Quick Start & Deployment Guide

Follow these simple commands to start the application in your local environment.

### 1. Clone the Repository
```bash
git clone https://github.com/your-username/telegram-ad-scheduler.git
cd telegram-ad-scheduler
```

### 2. Configure Environment File
Create your production `.env` file from the provided example template:
```bash
cp .env.example .env
```
Fill in your configuration variables, including your Telegram Bot Token and generate a secure Fernet Encryption Key:
```python
# To generate a TELEGRAM_SESSION_ENCRYPTION_KEY, run in a Python shell:
from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())
```

### 3. Launch Services with Docker Compose
```bash
docker-compose up -d --build
```
This single command builds and registers:
- `db`: PostgreSQL 16
- `redis`: Redis 7
- `web`: FastAPI Dashboard (exposes Port 3000)
- `bot`: Aiogram control service
- `celery_worker`: Background MTProto dispatcher
- `celery_beat`: Minute-level periodic ticking engine

### 4. Apply Database Migrations
Generate database tables using Alembic:
```bash
docker-compose exec web alembic upgrade head
```

### 5. Run Automated Tests
Execute the comprehensive Pytest verification suites:
```bash
docker-compose exec web pytest
```

---

## 🛡️ Database Maintenance & Safety Operations

### Backup the Database
```bash
./scripts/backup.sh
```
This exports a timestamped, gzip-compressed SQL dump of the PostgreSQL database to `./backups/`.

### Restore the Database
```bash
./scripts/restore.sh ./backups/db_backup_2026-07-14.sql.gz
```

---

## 🔒 Security Compliance Checklist

- [x] No unencrypted session strings exist on the database.
- [x] All OTP entries and passwords are wiped from memories immediately after connection.
- [x] Rate limiting prevents brute-forcing on authorization pages.
- [x] Web endpoints are protected against CSRF and carry CORS locks.
- [x] The bot token is never used to send campaign advertisements directly, avoiding Telegram Bot API bans.
