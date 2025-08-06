from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from google.cloud.firestore_v1.base_query import FieldFilter

from ..config.firebase import firebase_config

if TYPE_CHECKING:
    from google.cloud.firestore_v1.base_document import DocumentSnapshot


class SongService:
    def __init__(self):
        self.db = firebase_config.get_db()

    async def create_song(self, song_data: Dict[str, Any]) -> str:
        """Create a new song in Firestore"""
        song_ref = self.db.collection("songs").document()
        song_id = song_ref.id

        song_doc = {
            **song_data,
            "id": song_id,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "play_count": 0,
            "likes": 0,
            "is_active": True,
        }

        song_ref.set(song_doc)
        return song_id

    async def get_song_by_id(self, song_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific song by ID"""
        doc_ref = self.db.collection("songs").document(song_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        song_data = doc.to_dict()
        if not song_data:
            return None

        song_data["id"] = doc.id

        if "created_at" in song_data and song_data["created_at"]:
            song_data["created_at"] = str(song_data["created_at"])
        if "updated_at" in song_data and song_data["updated_at"]:
            song_data["updated_at"] = str(song_data["updated_at"])

        return song_data

    async def get_songs(
        self,
        limit: int = 50,
        offset: int = 0,
        filters: List[FieldFilter] | None = None,
        raw_filters: Dict[str, Any] | None = None,
    ) -> List[Dict[str, Any]]:
        """Get songs with pagination and optional filters"""
        query = self.db.collection("songs").where(
            filter=FieldFilter("is_active", "==", True)
        )

        if filters:
            for filter in filters:
                query = query.where(filter=filter)

        if raw_filters:
            for key, value in raw_filters.items():
                query = query.where(filter=FieldFilter(key, "==", value))

        query = query.limit(limit).offset(offset)
        docs = query.stream()
        songs = []
        doc: DocumentSnapshot
        for doc in docs:
            song_data = doc.to_dict()
            if not song_data:
                continue

            song_data["id"] = doc.id

            if "created_at" in song_data and song_data["created_at"]:
                song_data["created_at"] = str(song_data["created_at"])
            if "updated_at" in song_data and song_data["updated_at"]:
                song_data["updated_at"] = str(song_data["updated_at"])
            songs.append(song_data)

            if len(songs) >= limit:
                break

        total_query = self.db.collection("songs").where(
            filter=FieldFilter("is_active", "==", True)
        )
        if filters:
            for filter in filters:
                total_query = total_query.where(filter=filter)

        return songs

    async def search_songs(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Search songs by title, artist, or album"""

        songs = []

        title_query = (
            self.db.collection("songs")
            .where(filter=FieldFilter("is_active", "==", True))
            .limit(limit)
        )
        doc: DocumentSnapshot
        for doc in title_query.stream():
            song_data = doc.to_dict()
            if not song_data:
                continue

            title = song_data.get("title", "").lower()
            artists = [artist.lower() for artist in song_data.get("artists", [])]
            album = song_data.get("album", "").lower()

            query_lower = query.lower()

            if (
                query_lower in title
                or any(query_lower in artist for artist in artists)
                or query_lower in album
            ):
                song_data["id"] = doc.id
                if "created_at" in song_data and song_data["created_at"]:
                    song_data["created_at"] = str(song_data["created_at"])
                if "updated_at" in song_data and song_data["updated_at"]:
                    song_data["updated_at"] = str(song_data["updated_at"])
                songs.append(song_data)

            if len(songs) >= limit:
                break

        return songs

    async def update_song(
        self, song_id: str, update_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update a song"""
        doc_ref = self.db.collection("songs").document(song_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        update_data["updated_at"] = datetime.utcnow()
        doc_ref.update(update_data)

        return await self.get_song_by_id(song_id)

    async def delete_song(self, song_id: str) -> bool:
        """Soft delete a song (mark as inactive)"""
        doc_ref = self.db.collection("songs").document(song_id)
        doc = doc_ref.get()

        if not doc.exists:
            return False

        doc_ref.update({"is_active": False, "updated_at": datetime.utcnow()})

        return True

    async def increment_play_count(self, song_id: str) -> bool:
        """Increment the play count for a song"""
        doc_ref = self.db.collection("songs").document(song_id)
        doc = doc_ref.get()

        if not doc.exists:
            return False

        song_data = doc.to_dict()
        if not song_data:
            return False

        current_count = song_data.get("play_count", 0)
        doc_ref.update(
            {"play_count": current_count + 1, "updated_at": datetime.utcnow()}
        )

        return True

    async def get_popular_songs(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get popular songs sorted by play count"""

        query = self.db.collection("songs").where(
            filter=FieldFilter("is_active", "==", True)
        )

        docs = query.stream()
        songs = []

        for doc in docs:
            song_data = doc.to_dict()
            if not song_data:
                continue

            song_data["id"] = doc.id
            if "created_at" in song_data and song_data["created_at"]:
                song_data["created_at"] = str(song_data["created_at"])
            if "updated_at" in song_data and song_data["updated_at"]:
                song_data["updated_at"] = str(song_data["updated_at"])
            songs.append(song_data)

        songs.sort(key=lambda x: x.get("play_count", 0), reverse=True)
        return songs[:limit]

    async def get_recent_songs(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recently added songs"""
        query = (
            self.db.collection("songs")
            .where(filter=FieldFilter("is_active", "==", True))
            .limit(limit)
        )

        docs = query.stream()
        songs = []

        for doc in docs:
            song_data = doc.to_dict()
            if not song_data:
                continue

            song_data["id"] = doc.id
            if "created_at" in song_data and song_data["created_at"]:
                song_data["created_at"] = str(song_data["created_at"])
            if "updated_at" in song_data and song_data["updated_at"]:
                song_data["updated_at"] = str(song_data["updated_at"])
            songs.append(song_data)

        songs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return songs[:limit]


song_service = SongService()
