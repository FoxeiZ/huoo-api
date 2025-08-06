import os

from dotenv import load_dotenv
from fastapi import Header, HTTPException, status

load_dotenv()


async def get_admin_user(authorization: str = Header(...)) -> str:
    """
    Verify admin authentication for song management endpoints
    """
    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.replace("Bearer ", "")
    admin_token = os.getenv("ADMIN_TOKEN")

    if not admin_token or token != admin_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return "admin"
