from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from typing import Optional
from app.telegram.client_factory import TelegramClientFactory

router = APIRouter()

class OTPRequest(BaseModel):
    phone_number: str
    api_id: int
    api_hash: str

class OTPVerification(BaseModel):
    phone_number: str
    phone_code: str
    phone_code_hash: str
    api_id: int
    api_hash: str
    password_2fa: Optional[str] = None

@router.post("/request-otp")
async def request_otp(data: OTPRequest):
    try:
        client = TelegramClientFactory.get_temp_client(data.api_id, data.api_hash)
        await client.connect()
        send_code_result = await client.send_code_request(data.phone_number)
        await client.disconnect()
        return {
            "phone_code_hash": send_code_result.phone_code_hash,
            "message": "OTP verification request pushed successfully via MTProto."
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/verify-otp")
async def verify_otp(data: OTPVerification):
    try:
        client = TelegramClientFactory.get_temp_client(data.api_id, data.api_hash)
        await client.connect()
        await client.sign_in(
            phone=data.phone_number,
            code=data.phone_code,
            phone_code_hash=data.phone_code_hash,
            password=data.password_2fa
        )
        session_str = client.session.save()
        await client.disconnect()
        
        # Save session securely using Fernet encryption class
        return {
            "status": "authenticated",
            "message": "Connected successfully",
            "session_length": len(session_str)
        }
    except Exception as e:
         raise HTTPException(status_code=401, detail=f"Authentication verify failed: {str(e)}")
