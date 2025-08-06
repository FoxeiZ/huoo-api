import os
from typing import Any, Dict, Optional

import firebase_admin
from dotenv import load_dotenv
from fastapi import HTTPException, status
from firebase_admin import auth, credentials

load_dotenv()


class FirebaseAuth:
    _app = None

    @classmethod
    def _initialize_app(cls):
        """Initialize Firebase app if not already initialized"""
        if not cls._app and not firebase_admin._apps:
            cred_path = os.getenv(
                "FIREBASE_CREDENTIALS_PATH",
                "huooapi-firebase-adminsdk-fbsvc-09590fae16.json",
            )
            cred = credentials.Certificate(cred_path)
            cls._app = firebase_admin.initialize_app(cred)
        elif firebase_admin._apps:
            cls._app = firebase_admin.get_app()

    @staticmethod
    async def verify_token(token: str) -> Dict[str, Any]:
        """
        Verify Firebase ID token and return user information
        """
        try:
            if not firebase_admin._apps:
                FirebaseAuth._initialize_app()

            decoded_token = auth.verify_id_token(token)
            return decoded_token
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid authentication credentials: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )

    @staticmethod
    async def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
        """
        Get user information by email
        """
        try:
            if not firebase_admin._apps:
                FirebaseAuth._initialize_app()

            user = auth.get_user_by_email(email)
            return user.__dict__
        except auth.UserNotFoundError:
            return None
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error retrieving user: {str(e)}",
            )

    @staticmethod
    async def get_user_by_uid(uid: str) -> Optional[Dict[str, Any]]:
        """
        Get user information by UID
        """
        try:
            if not firebase_admin._apps:
                FirebaseAuth._initialize_app()

            user = auth.get_user(uid)
            return user.__dict__
        except auth.UserNotFoundError:
            return None
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error retrieving user: {str(e)}",
            )
