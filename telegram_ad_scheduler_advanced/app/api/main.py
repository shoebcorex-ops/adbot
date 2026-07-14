from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.v1 import auth, accounts, campaigns, admin, message_sources, branding

app = FastAPI(
    title="Telegram Advertisement Scheduler SaaS API",
    description="Production-grade API layer featuring multi-account auth, automated campaign dispatch, and billing operations.",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API endpoint registrations
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(accounts.router, prefix="/api/v1/accounts", tags=["Accounts"])
app.include_router(campaigns.router, prefix="/api/v1/campaigns", tags=["Campaigns"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin Portal"])
app.include_router(message_sources.router, prefix="/api/v1/message-sources", tags=["Message Sources"])
app.include_router(branding.router, prefix="/api/v1/branding", tags=["Branding Compliance"])

@app.get("/api/v1/health")
async def health_check():
    return {
        "status": "online",
        "environment": settings.APP_ENV,
        "features": ["multi-account", "billing", "automation", "compliance-checking"]
    }
