from __future__ import annotations

import os
from typing import TYPE_CHECKING, Optional

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import auth, credentials, firestore

if TYPE_CHECKING:
    from google.cloud.firestore_v1 import Client

load_dotenv()


class FirebaseConfig:
    _db: Optional[Client] = None
    _app: Optional[firebase_admin.App] = None

    @classmethod
    def initialize_app(cls):
        """Initialize Firebase app with service account key"""
        if not cls._app:
            cred_path = os.getenv(
                "FIREBASE_CREDENTIALS_PATH",
                "huooapi-firebase-adminsdk-fbsvc-09590fae16.json",
            )

            if os.path.exists(cred_path):
                cred = credentials.Certificate(cred_path)
                cls._app = firebase_admin.initialize_app(cred)
            else:
                raise FileNotFoundError(
                    f"Firebase credentials file not found at {cred_path}"
                )

    @classmethod
    def get_db(cls) -> Client:
        """Get Firestore database client"""
        if not cls._app:
            cls.initialize_app()

        if not cls._db:
            cls._db = firestore.client()

        return cls._db

    @classmethod
    def get_auth(cls):
        """Get Firebase Auth client"""
        if not cls._app:
            cls.initialize_app()
        return auth


firebase_config = FirebaseConfig()
