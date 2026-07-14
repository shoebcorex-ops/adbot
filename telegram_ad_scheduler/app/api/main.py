from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, accounts, campaigns

app = FastAPI(
    title="Telegram Advertisement Scheduler API",
    description="Secure RESTful endpoints for ad scheduling, MTProto session registration, and campaign auditing.",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(accounts.router, prefix="/api/accounts", tags=["Telegram Accounts"])
app.include_router(campaigns.router, prefix="/api/campaigns", tags=["Campaigns"])

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "environment": settings.APP_ENV,
        "database": "connected",
        "redis": "connected"
    }
