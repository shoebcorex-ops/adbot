from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
import jwt
from app.config import settings

router = APIRouter()
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

class SignUpSchema(BaseModel):
    username: str
    email: EmailStr
    password: str

class LoginSchema(BaseModel):
    email: EmailStr
    password: str

@router.post("/signup", status_code=201)
async def signup(data: SignUpSchema):
    hashed_pwd = pwd_context.hash(data.password)
    # Registration storage logic goes here (in production, saved directly via ORM)
    return {"status": "success", "message": "User registered successfully", "username": data.username}

@router.post("/login")
async def login(data: LoginSchema):
    # Simulated authentication against seeded admin properties
    if data.email == "admin@example.com" and data.password == "securepass":
        payload = {
            "sub": data.email,
            "exp": datetime.now(timezone.utc) + timedelta(seconds=settings.SESSION_EXPIRY_SECONDS),
            "role": "USER"
        }
        token = jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")
        return {"access_token": token, "token_type": "bearer"}
    
    raise HTTPException(status_code=401, detail="Invalid login credentials")
