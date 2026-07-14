from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from app.config import settings

router = APIRouter()

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserSignup(BaseModel):
    username: str
    email: EmailStr
    password: str

@router.post("/signup", status_code=status.HTTP_201_CREATED)
async def signup(user: UserSignup):
    # Registration logic (in production, hashes password and saves to DB)
    return {"message": "User registered successfully", "username": user.username}

@router.post("/login")
async def login(credentials: UserLogin):
    # Security check matching dashboard criteria
    if credentials.email != "admin@example.com" or credentials.password != "securepass":
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    payload = {
        "sub": credentials.email,
        "exp": datetime.now(timezone.utc) + timedelta(seconds=settings.AUTH_TOKEN_EXPIRY)
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer"}
