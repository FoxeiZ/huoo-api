from __future__ import annotations

import random
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List

from google.cloud.firestore_v1.base_query import FieldFilter

from ..config.firebase import firebase_config
from ..models.song import SongResponse
from .song_service import song_service

if TYPE_CHECKING:
    pass


class HomeService:
    def __init__(self):
        self.db = firebase_config.get_db()

    async def get_home_screen_data(self, user_id: str) -> Dict[str, Any]:
        """Get all home screen data for a user"""
        return {
            "continue_listening": await self.get_continue_listening(user_id),
            "top_mixes": await self.get_top_mixes(user_id),
            "recent_listening": await self.get_recent_listening(user_id),
            "user_stats": await self.get_user_stats(user_id),
        }

    async def get_continue_listening(
        self, user_id: str, limit: int = 6
    ) -> List[Dict[str, Any]]:
        """Get playlists and albums the user can continue listening to"""
        continue_items = []

        user_playlists_query = (
            self.db.collection("playlists")
            .where(filter=FieldFilter("user_id", "==", user_id))
            .limit(limit)
        )

        for doc in user_playlists_query.stream():
            playlist_data = doc.to_dict()
            if not playlist_data:
                continue

            item = {
                "id": doc.id,
                "title": playlist_data.get("name"),
                "type": "playlist",
                "color": self._generate_color(doc.id),
                "image_url": playlist_data.get(
                    "cover_url", "/covers/default_playlist.jpg"
                ),
                "last_played": playlist_data.get("updated_at", datetime.utcnow()),
                "is_new_release": False,
                "progress_percentage": 0.0,
            }

            if "updated_at" in item and item["last_played"]:
                if isinstance(item["last_played"], datetime):
                    item["last_played"] = str(item["last_played"])

            continue_items.append(item)

        remaining_slots = limit - len(continue_items)
        if remaining_slots > 0:
            albums = await self._get_popular_albums(remaining_slots)
            continue_items.extend(albums)

        return continue_items

    async def get_top_mixes(self, user_id: str, limit: int = 6) -> List[Dict[str, Any]]:
        """Get curated mixes for the user"""

        favorite_genres = await self._extract_favorite_genres(user_id)

        mixes = []

        for genre in favorite_genres[:3]:
            songs = []
            for song in await song_service.get_songs(
                limit=10, filters=[FieldFilter("genres", "array_contains", genre)]
            ):
                songs.append(
                    SongResponse(
                        id=song.get("id", ""),
                        title=song.get("title", ""),
                        artist_names=song.get("artists", []),
                        album_id=song.get("album_id"),
                        album_title=song.get("album"),
                        year=song.get("year"),
                        track_number=song.get("track_number", 0),
                        track_total=song.get("track_total", 0),
                        duration=song.get("duration"),
                        genres=song.get("genres", []),
                        disc_number=song.get("disc_number", 0),
                        total_disc=song.get("total_disc", 0),
                        lyrics=song.get("lyrics"),
                        rating=song.get("rating"),
                        path=song.get("path", ""),
                        cover=song.get("cover"),
                        play_count=song.get("play_count", 0),
                        likes=song.get("likes", 0),
                        created_at=str(song.get("created_at"))
                        if song.get("created_at")
                        else None,
                        updated_at=str(song.get("updated_at"))
                        if song.get("updated_at")
                        else None,
                    )
                )

            mix = {
                "id": f"mix_{genre.lower().replace(' ', '_')}",
                "title": f"{genre.title()} Mix",
                "type": "mix",
                "color": self._generate_color(genre),
                "image_url": f"/covers/{genre.lower()}_mix.jpg",
                "description": f"Your favorite {genre.lower()} songs",
                "songs": songs,
                "song_count": len(songs),
                "total_duration": sum(song.duration or 0 for song in songs),
            }
            mixes.append(mix)

        return mixes[:limit]

    async def get_recent_listening(
        self, user_id: str, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get user's recent listening history from separate collection"""

        history_ref = self.db.collection("listening_history")
        query = (
            history_ref.where(filter=FieldFilter("user_id", "==", user_id))
            .order_by("played_at", direction="DESCENDING")
            .limit(limit)
        )

        try:
            docs = query.stream()
            listening_history = [doc.to_dict() for doc in docs]
        except Exception:
            return []

        recent_items = []

        for history_item in listening_history:
            song_id = history_item.get("song_id")
            played_at = history_item.get("played_at")

            song_doc = await self._get_song_doc(song_id)
            if song_doc:
                item = {
                    "id": song_id,
                    "title": song_doc.get("title"),
                    "artist": ", ".join(song_doc.get("artists", [])),
                    "album": song_doc.get("album"),
                    "image_url": song_doc.get("cover", "/covers/default_song.jpg"),
                    "played_at": str(played_at)
                    if isinstance(played_at, datetime)
                    else played_at,
                    "duration": song_doc.get("duration"),
                }
                recent_items.append(item)

        return recent_items

    async def get_user_stats(self, user_id: str) -> Dict[str, Any]:
        """Get user statistics"""
        user_doc = await self._get_user_doc(user_id)

        if not user_doc:
            return {
                "total_listening_time": 0,
                "total_songs_played": 0,
                "total_playlists_created": 0,
                "favorite_genre": "Unknown",
            }

        stats = user_doc.get("stats", {})

        favorite_genre = await self._calculate_favorite_genre(user_id)

        return {
            "total_listening_time": stats.get("total_listening_time", 0),
            "total_songs_played": stats.get("total_songs_played", 0),
            "total_playlists_created": stats.get("total_playlists_created", 0),
            "favorite_genre": favorite_genre,
        }

    async def _get_user_doc(self, user_id: str) -> Dict[str, Any]:
        """Get user document"""
        doc_ref = self.db.collection("users").document(user_id)
        doc = doc_ref.get()

        if not doc.exists:
            return {}

        return doc.to_dict() or {}

    async def _get_song_doc(self, song_id: str) -> Dict[str, Any]:
        """Get song document"""
        doc_ref = self.db.collection("songs").document(song_id)
        doc = doc_ref.get()

        if not doc.exists:
            return {}

        return doc.to_dict() or {}

    async def _get_popular_albums(self, limit: int) -> List[Dict[str, Any]]:
        """Get popular albums as continue listening items"""

        songs_query = (
            self.db.collection("songs")
            .where(filter=FieldFilter("is_active", "==", True))
            .limit(50)
        )

        albums_dict = {}

        for doc in songs_query.stream():
            song_data = doc.to_dict()
            if not song_data:
                continue

            album = song_data.get("album")
            if album:
                if album not in albums_dict:
                    albums_dict[album] = {
                        "name": album,
                        "artist": song_data.get("artists", [None])[0],
                        "cover": song_data.get("cover"),
                        "song_count": 0,
                        "total_plays": 0,
                    }

                albums_dict[album]["song_count"] += 1
                albums_dict[album]["total_plays"] += song_data.get("play_count", 0)

        popular_albums = sorted(
            albums_dict.values(), key=lambda x: x["total_plays"], reverse=True
        )[:limit]

        continue_items = []
        for album in popular_albums:
            item = {
                "id": f"album_{album['name'].lower().replace(' ', '_')}",
                "title": album["name"],
                "type": "album",
                "color": self._generate_color(album["name"]),
                "image_url": album["cover"] or "/covers/default_album.jpg",
                "last_played": str(datetime.utcnow()),
                "is_new_release": False,
                "progress_percentage": 0.0,
            }
            continue_items.append(item)

        return continue_items

    async def get_recommended_songs(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get random recommended songs from the database"""
        try:
            songs_query = self.db.collection("songs").where(
                filter=FieldFilter("is_active", "==", True)
            )

            all_songs = []
            for doc in songs_query.stream():
                song_data = doc.to_dict()
                if not song_data:
                    continue

                song_data["id"] = doc.id
                all_songs.append(song_data)

            if len(all_songs) <= limit:
                return all_songs
            random.shuffle(all_songs)
            return all_songs[:limit]

        except Exception as e:
            print(f"Error getting recommended songs: {e}")
            return []

    async def _extract_favorite_genres(self, user_id: str) -> List[str]:
        """Extract user's favorite genres from listening history in separate collection"""

        history_ref = self.db.collection("listening_history")
        query = (
            history_ref.where(filter=FieldFilter("user_id", "==", user_id))
            .order_by("played_at", direction="DESCENDING")
            .limit(50)
        )

        try:
            docs = query.stream()
            listening_history = [doc.to_dict() for doc in docs]
        except Exception as e:
            print(f"Error fetching listening history: {e}")
            return ["Pop", "Rock", "Electronic"]

        if not listening_history:
            return ["Pop", "Rock", "Electronic"]

        genre_counts = {}

        for history_item in listening_history:
            song_id = history_item.get("song_id")
            song_doc = await self._get_song_doc(song_id)

            if song_doc:
                genres = song_doc.get("genres", [])
                for genre in genres:
                    if genre:
                        genre_counts[genre] = genre_counts.get(genre, 0) + 1

        if not genre_counts:
            return ["Pop", "Rock", "Electronic"]

        sorted_genres = sorted(
            genre_counts.keys(), key=lambda k: genre_counts[k], reverse=True
        )
        return sorted_genres[:10]

    async def _calculate_favorite_genre(self, user_id: str) -> str:
        """Calculate user's favorite genre based on listening history from separate collection"""

        history_ref = self.db.collection("listening_history")
        query = (
            history_ref.where(filter=FieldFilter("user_id", "==", user_id))
            .order_by("played_at", direction="DESCENDING")
            .limit(20)
        )

        try:
            docs = query.stream()
            listening_history = [doc.to_dict() for doc in docs]
        except Exception:
            return "Unknown"

        if not listening_history:
            return "Unknown"

        genre_counts = {}

        for history_item in listening_history:
            song_id = history_item.get("song_id")
            song_doc = await self._get_song_doc(song_id)

            if song_doc:
                genres = song_doc.get("genres", [])
                for genre in genres:
                    genre_counts[genre] = genre_counts.get(genre, 0) + 1

        if not genre_counts:
            return "Unknown"

        most_common_genre = max(genre_counts.keys(), key=lambda k: genre_counts[k])
        return most_common_genre

    def _generate_color(self, seed: str) -> str:
        """Generate a consistent color based on a seed string"""
        colors = [
            "#FF6B6B",
            "#4ECDC4",
            "#45B7D1",
            "#96CEB4",
            "#FFEAA7",
            "#DDA0DD",
            "#98D8C8",
            "#F7DC6F",
            "#BB8FCE",
            "#85C1E9",
            "#F8C471",
            "#82E0AA",
        ]

        hash_value = sum(ord(char) for char in seed)
        return colors[hash_value % len(colors)]


home_service = HomeService()
