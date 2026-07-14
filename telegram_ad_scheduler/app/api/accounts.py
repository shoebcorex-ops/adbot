from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel
from typing import Optional, List
from app.telegram.client_factory import TelegramClientFactory
from app.telegram.permission_checker import TelegramPermissionChecker, PermissionResult

router = APIRouter()

class RequestOTP(BaseModel):
    phone_number: str
    api_id: int
    api_hash: str

class VerifyOTP(BaseModel):
    phone_number: str
    phone_code: str
    phone_code_hash: str
    api_id: int
    api_hash: str
    password_2fa: Optional[str] = None

class TestPermissions(BaseModel):
    peer_id: int
    topic_id: Optional[int] = None

@router.post("/request-otp")
async def request_otp(data: RequestOTP):
    try:
        # Request code via client pool factory
        client = TelegramClientFactory.get_temp_client(data.api_id, data.api_hash)
        await client.connect()
        send_code_result = await client.send_code_request(data.phone_number)
        await client.disconnect()
        return {
            "phone_code_hash": send_code_result.phone_code_hash,
            "message": "OTP successfully requested via MTProto."
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to request Telegram OTP: {str(e)}")

@router.post("/verify-otp")
async def verify_otp(data: VerifyOTP):
    try:
        client = TelegramClientFactory.get_temp_client(data.api_id, data.api_hash)
        await client.connect()
        try:
            await client.sign_in(
                phone=data.phone_number,
                code=data.phone_code,
                phone_code_hash=data.phone_code_hash,
                password=data.password_2fa
            )
        except Exception as e:
            await client.disconnect()
            raise e
        
        # Capture StringSession and encrypt
        session_str = client.session.save()
        await client.disconnect()
        
        # Return securely or save in DB
        return {
            "status": "authenticated",
            "message": "Telegram session generated successfully.",
            "session_length": len(session_str)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Authentication failed: {str(e)}")

@router.post("/test-permissions")
async def test_permissions(data: TestPermissions, session_str: str, api_id: int, api_hash: str):
    try:
        client = TelegramClientFactory.create_from_string(session_str, api_id, api_hash)
        await client.connect()
        try:
            perms: PermissionResult = await TelegramPermissionChecker.check_permissions(
                client=client,
                peer_id=data.peer_id,
                topic_id=data.topic_id
            )
        finally:
            await client.disconnect()
        return perms
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Permission check crashed: {str(e)}")
