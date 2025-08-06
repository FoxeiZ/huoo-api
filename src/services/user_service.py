from datetime import datetime
from typing import Any, Dict, Optional

from ..config.firebase import firebase_config
from .song_service import song_service


class UserService:
    def __init__(self):
        self.db = firebase_config.get_db()

    async def create_user_profile(self, user_id: str, user_data: Dict[str, Any]) -> str:
        """Create a new user profile in Firestore"""
        user_ref = self.db.collection("users").document(user_id)

        user_doc = {
            **user_data,
            "id": user_id,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "favorite_artists": [],
            "favorite_albums": [],
            "stats": {
                "total_listening_time": 0,
                "total_songs_played": 0,
                "total_playlists_created": 0,
            },
        }

        user_ref.set(user_doc)
        return user_id

    async def get_user_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user profile by ID"""
        doc_ref = self.db.collection("users").document(user_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        user_data = doc.to_dict()
        if not user_data:
            return None

        user_data["id"] = doc.id

        if "created_at" in user_data and user_data["created_at"]:
            user_data["created_at"] = str(user_data["created_at"])
        if "updated_at" in user_data and user_data["updated_at"]:
            user_data["updated_at"] = str(user_data["updated_at"])

        return user_data

    async def update_user_profile(
        self, user_id: str, update_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update user profile"""
        doc_ref = self.db.collection("users").document(user_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        update_data["updated_at"] = datetime.utcnow()
        doc_ref.update(update_data)

        return await self.get_user_profile(user_id)

    async def add_to_listening_history(self, user_id: str, song_id: str) -> bool:
        """Add a song to user's listening history in a separate collection"""

        user_ref = self.db.collection("users").document(user_id)
        user_doc = user_ref.get()

        if not user_doc.exists:
            return False

        history_ref = self.db.collection("listening_history")

        history_item = {
            "user_id": user_id,
            "song_id": song_id,
            "played_at": datetime.utcnow(),
        }

        history_ref.add(history_item)

        user_data = user_doc.to_dict()
        if user_data:
            stats = user_data.get("stats", {})
            stats["total_songs_played"] = stats.get("total_songs_played", 0) + 1

            user_ref.update(
                {
                    "stats": stats,
                    "updated_at": datetime.utcnow(),
                }
            )

        return True

    async def toggle_favorite_song(self, user_id: str, song_id: str) -> Dict[str, Any]:
        """Toggle a song in user's favorites using a separate collection"""
        # Check if user exists
        user_ref = self.db.collection("users").document(user_id)
        user_doc = user_ref.get()

        if not user_doc.exists:
            return {"success": False, "message": "User not found"}

        # Check if favorite already exists
        favorites_ref = self.db.collection("user_favorites")
        favorite_query = favorites_ref.where("user_id", "==", user_id).where(
            "song_id", "==", song_id
        )
        existing_favorites = list(favorite_query.stream())

        if existing_favorites:
            # Remove from favorites
            for favorite_doc in existing_favorites:
                favorite_doc.reference.delete()
            action = "removed"
            is_favorite = False
        else:
            # Add to favorites
            favorite_item = {
                "user_id": user_id,
                "song_id": song_id,
                "added_at": datetime.utcnow(),
            }
            favorites_ref.add(favorite_item)
            action = "added"
            is_favorite = True

        return {"success": True, "action": action, "is_favorite": is_favorite}

    async def get_user_favorite_songs(self, user_id: str, limit: int = 100) -> list:
        """Get user's favorite songs from separate collection"""
        favorites_ref = self.db.collection("user_favorites")

        query = (
            favorites_ref.where("user_id", "==", user_id)
            .order_by("added_at", direction="DESCENDING")
            .limit(limit)
        )

        docs = query.stream()

        favorites = []
        for doc in docs:
            favorite_item = doc.to_dict()
            favorite_item["id"] = doc.id

            if "added_at" in favorite_item and favorite_item["added_at"]:
                favorite_item["added_at"] = str(favorite_item["added_at"])

            favorites.append(favorite_item)

        return favorites

    async def is_song_favorited(self, user_id: str, song_id: str) -> bool:
        """Check if a song is in user's favorites"""
        favorites_ref = self.db.collection("user_favorites")
        favorite_query = favorites_ref.where("user_id", "==", user_id).where(
            "song_id", "==", song_id
        )
        existing_favorites = list(favorite_query.stream())

        return len(existing_favorites) > 0

    async def get_listening_history(self, user_id: str, limit: int = 100) -> list:
        """Get user's listening history from separate collection"""
        history_ref = self.db.collection("listening_history")

        query = (
            history_ref.where("user_id", "==", user_id)
            .order_by("played_at", direction="DESCENDING")
            .limit(limit)
        )

        docs = query.stream()

        history = []
        for doc in docs:
            history_item = doc.to_dict()
            history_item["id"] = doc.id

            if "played_at" in history_item and history_item["played_at"]:
                history_item["played_at"] = str(history_item["played_at"])

            song = await song_service.get_song_by_id(history_item["song_id"])
            if song:
                history.append(song)

        return history

    async def get_user_favorite_songs_with_details(
        self, user_id: str, limit: int = 100
    ) -> list:
        """Get user's favorite songs with song details"""
        # First get the favorite song IDs
        favorites = await self.get_user_favorite_songs(user_id, limit)

        if not favorites:
            return []

        # Extract song IDs
        song_ids = [fav["song_id"] for fav in favorites]

        # Get song details
        songs_ref = self.db.collection("songs")
        songs_with_details = []

        # Firestore 'in' queries are limited to 10 items, so we need to batch
        batch_size = 10
        for i in range(0, len(song_ids), batch_size):
            batch_ids = song_ids[i : i + batch_size]
            query = songs_ref.where("id", "in", batch_ids)
            docs = query.stream()

            for doc in docs:
                song_data = doc.to_dict()
                song_data["id"] = doc.id

                # Find the corresponding favorite entry to get added_at timestamp
                matching_favorite = next(
                    (fav for fav in favorites if fav["song_id"] == song_data["id"]),
                    None,
                )
                if matching_favorite:
                    song_data["favorited_at"] = matching_favorite["added_at"]

                songs_with_details.append(song_data)

        # Sort by favorited_at (most recent first)
        songs_with_details.sort(key=lambda x: x.get("favorited_at", ""), reverse=True)

        return songs_with_details

    async def get_user_favorited_song_ids(self, user_id: str) -> set:
        """Get a set of song IDs that are favorited by the user for quick lookup"""
        favorites = await self.get_user_favorite_songs(user_id)
        return {fav["song_id"] for fav in favorites}


user_service = UserService()
