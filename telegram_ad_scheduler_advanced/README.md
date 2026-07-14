# 🚀 Telegram Advertisement Scheduler Advanced SaaS Platform

A production-grade, highly secure SaaS application built with Python 3.12, FastAPI, Aiogram 3.x, Telethon, Celery, Redis, and PostgreSQL. Preconfigured for deployment in containerized multi-service Docker Compose environments on an Ubuntu VPS.

## 🌟 Advanced SaaS Features Included

1. **Guided User Onboarding**: Welcomes new users, checks safety terms, anti-spam policies, requests MTProto authorization, handles group discovery, and creates first scheduler template safely.
2. **Multi-Account MTProto Pool**: Integrates concurrent connection management with Telethon. Encrypts sensitive sessions in-memory exclusively (via AES-256-GCM Cryptography Fernet). No raw OTP or 2FA credentials are ever stored.
3. **Smart Permissions Checker**: Queries live group/channel permissions (slow-mode, restriction statuses, broadcast permissions, and closed forum topics) natively before dispatch. No Admin privileges required for ordinary groups.
4. **Idempotency Safeguards**: Features `SELECT FOR UPDATE SKIP LOCKED` and unique Redis idempotency keys to completely eliminate duplicate double-posts on retry.
5. **Billing & Usage Enforcement**: Integrates payment provider interfaces for Stripe and Razorpay with secure, idempotent, server-side verified webhook handlers.
6. **Automation Rules Engine**: Automated retry triggers, channel muting detection, conditional execution flows, loop-mitigation caps, and global rules kill-switches.
7. **Complete Admin Cockpit**: Multi-role admin logons, Argon2 secure crypts, comprehensive system metrics trackers, active campaign pause controls, and immutable security audit logs.
8. **Automated Testing Suite**: Full pytest coverage for encryption, permissions, quotas, and automation loop protections.

---

## 🛠️ Instant VPS Deployment Instructions

To deploy this platform onto your clean Ubuntu VPS:

### Step 1: Install Docker & Compose
```bash
sudo apt update
sudo apt install -y docker.io docker-compose
sudo systemctl enable --now docker
```

### Step 2: Configure Environment Variables
Copy the template `.env.example` to `.env` and fill in your secure credentials:
```bash
cp .env.example .env
# Edit details
nano .env
```
Ensure you generate a secure AES key:
```bash
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### Step 3: Run Setup & Compose Orchestration
```bash
# Set up secure self-signed certs for testing (or mount your Let's Encrypt certificates to ./certs)
mkdir -p certs
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout certs/privkey.pem -out certs/fullchain.pem

# Build and launch all services in background
docker compose up -d --build
```

---

## 🧪 Testing and Verification
Run the comprehensive automated testing suite inside the web service container:
```bash
docker compose exec web pytest
```
