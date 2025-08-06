from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, Optional

from google.cloud.firestore_v1.base_query import FieldFilter

from ..config.firebase import firebase_config
from ..utils.singleton import Singleton

if TYPE_CHECKING:
    from google.cloud import firestore_v1


class PlaylistService(Singleton):
    def __init__(self):
        self.db = firebase_config.get_db()

    async def create_playlist(self, user_id: str, playlist_data: Dict[str, Any]) -> str:
        """Create a new playlist in Firestore"""
        playlist_ref = self.db.collection("playlists").document()
        playlist_id = playlist_ref.id

        playlist_doc = {
            **playlist_data,
            "id": playlist_id,
            "user_id": user_id,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "songs": [],
        }

        playlist_ref.set(playlist_doc)
        return playlist_id

    async def get_user_playlists(
        self, user_id: str, limit: int = 10, offset: int = 0
    ) -> Dict[str, Any]:
        """Get playlists for a specific user with pagination"""
        query = (
            self.db.collection("playlists")
            .where(filter=FieldFilter("user_id", "==", user_id))
            .limit(limit)
            .offset(offset)
        )

        docs = query.stream()
        playlists = []

        doc: firestore_v1.DocumentSnapshot
        for doc in docs:
            playlist_data = doc.to_dict()
            if not playlist_data:
                continue

            playlist_data["id"] = doc.id

            if "created_at" in playlist_data and playlist_data["created_at"]:
                playlist_data["created_at"] = str(playlist_data["created_at"])
            if "updated_at" in playlist_data and playlist_data["updated_at"]:
                playlist_data["updated_at"] = str(playlist_data["updated_at"])
            playlists.append(playlist_data)

        playlists.sort(key=lambda x: x.get("created_at", ""), reverse=True)

        total_query = self.db.collection("playlists").where(
            filter=FieldFilter("user_id", "==", user_id)
        )
        total = len(list(total_query.stream()))

        return {
            "playlists": playlists,
            "total": total,
            "limit": limit,
            "offset": offset,
        }

    async def get_playlist_by_id(
        self, playlist_id: str, user_id: str
    ) -> Optional[Dict[str, Any]]:
        """Get a specific playlist by ID"""
        doc_ref = self.db.collection("playlists").document(playlist_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        playlist_data = doc.to_dict()
        if not playlist_data:
            return None

        if playlist_data.get("user_id") != user_id and not playlist_data.get(
            "is_public", False
        ):
            return None

        playlist_data["id"] = doc.id

        if "created_at" in playlist_data and playlist_data["created_at"]:
            playlist_data["created_at"] = str(playlist_data["created_at"])
        if "updated_at" in playlist_data and playlist_data["updated_at"]:
            playlist_data["updated_at"] = str(playlist_data["updated_at"])

        return playlist_data

    async def update_playlist(
        self, playlist_id: str, user_id: str, update_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update a playlist"""
        doc_ref = self.db.collection("playlists").document(playlist_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        playlist_data = doc.to_dict()
        if not playlist_data:
            return None

        if playlist_data.get("user_id") != user_id:
            return None

        update_data["updated_at"] = datetime.utcnow()
        doc_ref.update(update_data)

        updated_doc = doc_ref.get()
        updated_data = updated_doc.to_dict()
        if not updated_data:
            return None

        updated_data["id"] = updated_doc.id

        if "created_at" in updated_data and updated_data["created_at"]:
            updated_data["created_at"] = str(updated_data["created_at"])
        if "updated_at" in updated_data and updated_data["updated_at"]:
            updated_data["updated_at"] = str(updated_data["updated_at"])

        return updated_data

    async def delete_playlist(self, playlist_id: str, user_id: str) -> bool:
        """Delete a playlist"""
        doc_ref = self.db.collection("playlists").document(playlist_id)
        doc = doc_ref.get()

        if not doc.exists:
            return False

        playlist_data = doc.to_dict()
        if not playlist_data:
            return False

        if playlist_data.get("user_id") != user_id:
            return False

        doc_ref.delete()
        return True

    async def add_song_to_playlist(
        self, playlist_id: str, user_id: str, song_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Add a song to a playlist"""
        doc_ref = self.db.collection("playlists").document(playlist_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        playlist_data = doc.to_dict()
        if not playlist_data:
            return None

        if playlist_data.get("user_id") != user_id:
            return None

        songs = playlist_data.get("songs", [])
        if any(song.get("id") == song_data["id"] for song in songs):
            raise ValueError("Song already exists in playlist")

        songs.append(song_data)

        doc_ref.update(
            {"songs": songs, "song_count": len(songs), "updated_at": datetime.utcnow()}
        )

        return song_data

    async def remove_song_from_playlist(
        self, playlist_id: str, song_id: str, user_id: str
    ) -> Optional[Dict[str, Any]]:
        """Remove a song from a playlist"""
        doc_ref = self.db.collection("playlists").document(playlist_id)
        doc = doc_ref.get()

        if not doc.exists:
            return None

        playlist_data = doc.to_dict()
        if not playlist_data:
            return None

        if playlist_data.get("user_id") != user_id:
            return None

        songs = playlist_data.get("songs", [])
        removed_song = None

        for i, song in enumerate(songs):
            if song.get("id") == song_id:
                removed_song = songs.pop(i)
                break

        if not removed_song:
            return None

        doc_ref.update(
            {"songs": songs, "song_count": len(songs), "updated_at": datetime.utcnow()}
        )

        return removed_song
