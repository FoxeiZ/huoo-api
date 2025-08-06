import uuid
from collections import Counter
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from google.cloud.firestore_v1 import FieldFilter

from src.models.artist import Artist, ArtistCreateRequest, ArtistUpdateRequest

from ..config.firebase import firebase_config


class ArtistService:
    def __init__(self):
        self.db = firebase_config.get_db()
        self.collection_name = "artists"

    async def create_artist(
        self, artist_data: ArtistCreateRequest, user_id: str
    ) -> Artist:
        """Create a new artist"""

        existing = await self.get_artist_by_name(artist_data.name)
        if existing:
            raise HTTPException(
                status_code=400, detail="Artist with this name already exists"
            )

        artist_id = str(uuid.uuid4())
        now = datetime.utcnow()

        artist_doc = {
            "id": artist_id,
            "name": artist_data.name,
            "image_uri": artist_data.image_uri,
            "bio": artist_data.bio,
            "song_count": 0,
            "album_count": 0,
            "total_duration": 0,
            "genres": [],
            "created_at": str(now),
            "updated_at": str(now),
            "created_by": user_id,
        }

        artist_ref = self.db.collection(self.collection_name).document(artist_id)
        artist_ref.set(artist_doc)
        return Artist(**artist_doc)

    async def get_artist(self, artist_id: str) -> Optional[Artist]:
        """Get artist by ID"""
        doc_ref = self.db.collection(self.collection_name).document(artist_id)
        doc = doc_ref.get()
        if doc.exists:
            artist_data = doc.to_dict()
            if not artist_data:
                return None

            artist_stats = await self._calculate_artist_stats(artist_id)
            artist_data.update(artist_stats)
            return Artist(**artist_data)
        return None

    async def get_artist_by_name(self, name: str) -> Optional[Artist]:
        """Get artist by name"""
        query = (
            self.db.collection(self.collection_name)
            .where(filter=FieldFilter("name", "==", name))
            .limit(1)
        )

        docs = query.stream()
        for doc in docs:
            artist_data = doc.to_dict()
            artist_data["id"] = doc.id

            artist_stats = await self._calculate_artist_stats(doc.id)
            artist_data.update(artist_stats)

            return Artist(**artist_data)
        return None

    async def get_artist_with_details(self, artist_id: str) -> Optional[Dict[str, Any]]:
        """Get artist with albums and top songs"""
        artist = await self.get_artist(artist_id)
        if not artist:
            return None

        albums = await self._get_artist_albums(artist_id)

        top_songs = await self._get_artist_top_songs(artist_id, limit=10)

        artist_dict = artist.dict()
        artist_dict["albums"] = albums
        artist_dict["top_songs"] = top_songs
        return artist_dict

    async def update_artist(
        self, artist_id: str, artist_data: ArtistUpdateRequest, user_id: str
    ) -> Optional[Artist]:
        """Update an artist"""
        existing_artist = await self.get_artist(artist_id)
        if not existing_artist:
            return None

        update_data = {}
        if artist_data.name is not None:
            existing_by_name = await self.get_artist_by_name(artist_data.name)
            if existing_by_name and existing_by_name.id != artist_id:
                raise HTTPException(
                    status_code=400, detail="Artist with this name already exists"
                )
            update_data["name"] = artist_data.name

        if artist_data.image_uri is not None:
            update_data["image_uri"] = artist_data.image_uri
        if artist_data.bio is not None:
            update_data["bio"] = artist_data.bio

        if update_data:
            update_data["updated_at"] = str(datetime.utcnow())
            doc_ref = self.db.collection(self.collection_name).document(artist_id)
            doc_ref.update(update_data)

        return await self.get_artist(artist_id)

    async def delete_artist(self, artist_id: str, user_id: str) -> bool:
        """Delete an artist and update related songs/albums"""
        artist = await self.get_artist(artist_id)
        if not artist:
            return False

        songs_collection = self.db.collection("songs")
        songs_query = songs_collection.where(
            filter=FieldFilter("artist_names", "array_contains", artist.name)
        )

        songs_docs = songs_query.stream()
        for doc in songs_docs:
            song_data = doc.to_dict()
            artist_names = song_data.get("artist_names", [])
            if artist.name in artist_names:
                artist_names.remove(artist.name)
                doc.reference.update(
                    {
                        "artist_names": artist_names,
                        "updated_at": str(datetime.utcnow()),
                    }
                )

        albums_collection = self.db.collection("albums")
        albums_query = albums_collection.where(
            filter=FieldFilter("artist_names", "array_contains", artist.name)
        )

        albums_docs = albums_query.stream()
        for doc in albums_docs:
            album_data = doc.to_dict()
            artist_names = album_data.get("artist_names", [])
            if artist.name in artist_names:
                artist_names.remove(artist.name)
                doc.reference.update(
                    {
                        "artist_names": artist_names,
                        "updated_at": str(datetime.utcnow()),
                    }
                )

        doc_ref = self.db.collection(self.collection_name).document(artist_id)
        doc_ref.delete()
        return True

    async def get_artists(
        self,
        limit: int = 50,
        offset: int = 0,
        genre: Optional[str] = None,
        has_albums: Optional[bool] = None,
    ) -> List[Artist]:
        """Get artists with optional filters"""
        query = self.db.collection(self.collection_name)

        if genre:
            query = query.where(filter=FieldFilter("genres", "array_contains", genre))

        query = query.order_by("name").offset(offset).limit(limit)

        docs = query.stream()
        artists = []
        for doc in docs:
            artist_data = doc.to_dict()
            artist_data["id"] = doc.id

            artist_stats = await self._calculate_artist_stats(doc.id)
            artist_data.update(artist_stats)

            if has_albums is not None:
                if (has_albums and artist_stats["album_count"] == 0) or (
                    not has_albums and artist_stats["album_count"] > 0
                ):
                    continue

            artists.append(Artist(**artist_data))

        return artists

    async def search_artists(self, query: str, limit: int = 50) -> List[Artist]:
        """Search artists by name"""

        query_lower = query.lower()

        collection = self.db.collection(self.collection_name)
        docs = (
            collection.order_by("name")
            .start_at([query_lower])
            .end_at([query_lower + "\uf8ff"])
            .limit(limit)
            .stream()
        )

        artists = []
        for doc in docs:
            artist_data = doc.to_dict()
            artist_data["id"] = doc.id

            artist_stats = await self._calculate_artist_stats(doc.id)
            artist_data.update(artist_stats)

            artists.append(Artist(**artist_data))

        return artists

    async def get_popular_artists(self, limit: int = 20) -> List[Artist]:
        """Get popular artists based on song play counts"""

        artists_query = self.db.collection(self.collection_name)
        artists_docs = artists_query.stream()

        artist_popularity = []
        for doc in artists_docs:
            artist_data = doc.to_dict()
            artist_data["id"] = doc.id

            total_plays = await self._get_artist_total_plays(artist_data["name"])
            popularity_score = total_plays

            artist_stats = await self._calculate_artist_stats(doc.id)
            artist_data.update(artist_stats)

            artist_popularity.append((Artist(**artist_data), popularity_score))

        artist_popularity.sort(key=lambda x: x[1], reverse=True)
        return [artist for artist, _ in artist_popularity[:limit]]

    async def get_recent_artists(self, limit: int = 20) -> List[Artist]:
        """Get recently added artists"""
        query = (
            self.db.collection(self.collection_name)
            .order_by("created_at", direction="DESCENDING")
            .limit(limit)
        )

        docs = query.stream()
        artists = []
        for doc in docs:
            artist_data = doc.to_dict()
            artist_data["id"] = doc.id

            artist_stats = await self._calculate_artist_stats(doc.id)
            artist_data.update(artist_stats)

            artists.append(Artist(**artist_data))

        return artists

    async def get_artists_by_genre(self, genre: str, limit: int = 50) -> List[Artist]:
        """Get artists by genre"""
        query = (
            self.db.collection(self.collection_name)
            .where(filter=FieldFilter("genres", "array_contains", genre))
            .order_by("name")
            .limit(limit)
        )

        docs = query.stream()
        artists = []
        for doc in docs:
            artist_data = doc.to_dict()
            artist_data["id"] = doc.id

            artist_stats = await self._calculate_artist_stats(doc.id)
            artist_data.update(artist_stats)

            artists.append(Artist(**artist_data))

        return artists

    async def _calculate_artist_stats(self, artist_id: str) -> Dict[str, Any]:
        """Calculate artist statistics from their songs and albums"""
        doc_ref = self.db.collection(self.collection_name).document(artist_id)
        doc = doc_ref.get()
        if not doc.exists:
            return {
                "song_count": 0,
                "album_count": 0,
                "total_duration": 0,
                "genres": [],
            }

        artist_data = doc.to_dict()
        if not artist_data:
            return {
                "song_count": 0,
                "album_count": 0,
                "total_duration": 0,
                "genres": [],
            }
        artist_name = artist_data["name"]

        songs_collection = self.db.collection("songs")
        songs_query = songs_collection.where(
            filter=FieldFilter("artist_names", "array_contains", artist_name)
        )

        songs_docs = songs_query.stream()
        song_count = 0
        total_duration = 0
        all_genres = []

        for doc in songs_docs:
            song_data = doc.to_dict()
            song_count += 1
            total_duration += song_data.get("duration", 0)
            all_genres.extend(song_data.get("genres", []))

        albums_collection = self.db.collection("albums")
        albums_query = albums_collection.where(
            filter=FieldFilter("artist_names", "array_contains", artist_name)
        )

        albums_docs = albums_query.stream()
        album_count = sum(1 for _ in albums_docs)

        genre_counts = Counter(all_genres)
        top_genres = [genre for genre, _ in genre_counts.most_common(5)]

        return {
            "song_count": song_count,
            "album_count": album_count,
            "total_duration": total_duration,
            "genres": top_genres,
        }

    async def _get_artist_total_plays(self, artist_name: str) -> int:
        """Get total play count for all songs by artist"""
        songs_collection = self.db.collection("songs")
        songs_query = songs_collection.where(
            filter=FieldFilter("artist_names", "array_contains", artist_name)
        )

        songs_docs = songs_query.stream()
        total_plays = 0

        for doc in songs_docs:
            song_data = doc.to_dict()
            total_plays += song_data.get("play_count", 0)

        return total_plays

    async def _get_artist_albums(self, artist_id: str) -> List[Dict[str, Any]]:
        """Get all albums for an artist"""
        doc_ref = self.db.collection(self.collection_name).document(artist_id)
        doc = doc_ref.get()
        if not doc.exists:
            return []

        artist_data = doc.to_dict()
        if not artist_data:
            return []
        artist_name = artist_data["name"]

        albums_collection = self.db.collection("albums")
        albums_query = albums_collection.where(
            filter=FieldFilter("artist_names", "array_contains", artist_name)
        ).order_by("release_date", direction="DESCENDING")

        albums_docs = albums_query.stream()
        albums = []
        for doc in albums_docs:
            album_data = doc.to_dict()
            album_data["id"] = doc.id
            albums.append(album_data)

        return albums

    async def _get_artist_top_songs(
        self, artist_id: str, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get top songs for an artist based on play count"""
        doc_ref = self.db.collection(self.collection_name).document(artist_id)
        doc = doc_ref.get()
        if not doc.exists:
            return []

        artist_data = doc.to_dict()
        if not artist_data:
            return []
        artist_name = artist_data["name"]

        songs_collection = self.db.collection("songs")
        songs_query = (
            songs_collection.where(
                filter=FieldFilter("artist_names", "array_contains", artist_name)
            )
            .order_by("play_count", direction="DESCENDING")
            .limit(limit)
        )

        songs_docs = songs_query.stream()
        songs = []
        for doc in songs_docs:
            song_data = doc.to_dict()
            song_data["id"] = doc.id
            songs.append(song_data)

        return songs
