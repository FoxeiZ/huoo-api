import os

from dotenv import load_dotenv
from fastapi import Header, HTTPException, status

from ..firebase_auth import FirebaseAuth

load_dotenv()


async def get_current_user(authorization: str = Header(...)) -> str:
    """
    Get the current user ID from the Authorization header
    Accepts both Firebase tokens and admin token
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.replace("Bearer ", "")

    admin_token = os.getenv("ADMIN_TOKEN")
    if admin_token and token == admin_token:
        return "admin"

    try:
        user_data = await FirebaseAuth.verify_token(token)
        uid = user_data.get("uid")

        if not uid:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid user token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return uid
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
