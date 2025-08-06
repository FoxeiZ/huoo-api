import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import HTTPException
from google.cloud.firestore_v1 import FieldFilter

from src.config.firebase import firebase_config
from src.models.album import Album, AlbumCreateRequest, AlbumUpdateRequest
from src.utils.singleton import Singleton


class AlbumService(Singleton):
    def __init__(self):
        self.db = firebase_config.get_db()
        self.collection_name = "albums"

    async def create_album(self, album_data: AlbumCreateRequest, user_id: str) -> Album:
        """Create a new album"""

        existing = await self._get_album_by_title_and_artists(
            album_data.title, album_data.artist_names
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail="Album with this title and artists already exists",
            )

        album_id = str(uuid.uuid4())
        now = datetime.utcnow()

        album_doc = {
            "id": album_id,
            "title": album_data.title,
            "cover_uri": album_data.cover_uri,
            "release_date": str(album_data.release_date)
            if album_data.release_date
            else None,
            "artist_names": album_data.artist_names,
            "song_count": 0,
            "total_duration": 0,
            "created_at": str(now),
            "updated_at": str(now),
            "created_by": user_id,
        }

        album_ref = self.db.collection(self.collection_name).document(album_id)
        album_ref.set(album_doc)
        return Album(**album_doc)

    async def get_album(self, album_id: str) -> Optional[Album]:
        """Get album by ID"""
        doc_ref = self.db.collection(self.collection_name).document(album_id)
        doc = doc_ref.get()
        if doc.exists:
            album_data = doc.to_dict()
            if not album_data:
                return None

            album_stats = await self._calculate_album_stats(album_id)
            album_data.update(album_stats)
            return Album(**album_data)
        return None

    async def get_album_with_songs(self, album_id: str) -> Optional[Dict[str, Any]]:
        """Get album with its songs"""
        album = await self.get_album(album_id)
        if not album:
            return None

        songs_collection = self.db.collection("songs")
        songs_query = songs_collection.where(
            filter=FieldFilter("album_id", "==", album_id)
        ).order_by("track_number")

        songs_docs = songs_query.stream()
        songs = []
        for doc in songs_docs:
            song_data = doc.to_dict()
            song_data["id"] = doc.id
            songs.append(song_data)

        album_dict = album.dict()
        album_dict["songs"] = songs
        return album_dict

    async def update_album(
        self, album_id: str, album_data: AlbumUpdateRequest, user_id: str
    ) -> Optional[Album]:
        """Update an album"""
        existing_album = await self.get_album(album_id)
        if not existing_album:
            return None

        update_data = {}
        if album_data.title is not None:
            update_data["title"] = album_data.title
        if album_data.cover_uri is not None:
            update_data["cover_uri"] = album_data.cover_uri
        if album_data.release_date is not None:
            update_data["release_date"] = str(album_data.release_date)
        if album_data.artist_names is not None:
            update_data["artist_names"] = album_data.artist_names

        if update_data:
            update_data["updated_at"] = str(datetime.utcnow())
            doc_ref = self.db.collection(self.collection_name).document(album_id)
            doc_ref.update(update_data)

        return await self.get_album(album_id)

    async def delete_album(self, album_id: str, user_id: str) -> bool:
        """Delete an album and update related songs"""
        album = await self.get_album(album_id)
        if not album:
            return False

        songs_collection = self.db.collection("songs")
        songs_query = songs_collection.where(
            filter=FieldFilter("album_id", "==", album_id)
        )

        songs_docs = songs_query.stream()
        for doc in songs_docs:
            doc.reference.update(
                {
                    "album_id": None,
                    "album_title": None,
                    "updated_at": str(datetime.utcnow()),
                }
            )

        doc_ref = self.db.collection(self.collection_name).document(album_id)
        doc_ref.delete()
        return True

    async def get_albums(
        self,
        limit: int = 50,
        offset: int = 0,
        artist: Optional[str] = None,
        year: Optional[int] = None,
        genre: Optional[str] = None,
    ) -> List[Album]:
        """Get albums with optional filters"""
        query = self.db.collection(self.collection_name)

        if artist:
            query = query.where(
                filter=FieldFilter("artist_names", "array_contains", artist)
            )

        if year:
            start_date = f"{year}-01-01T00:00:00"
            end_date = f"{year}-12-31T23:59:59"
            query = query.where(filter=FieldFilter("release_date", ">=", start_date))
            query = query.where(filter=FieldFilter("release_date", "<=", end_date))

        query = query.order_by("title").offset(offset).limit(limit)

        docs = query.stream()
        albums = []
        for doc in docs:
            album_data = doc.to_dict()
            album_data["id"] = doc.id

            album_stats = await self._calculate_album_stats(doc.id)
            album_data.update(album_stats)

            albums.append(Album(**album_data))

        return albums

    async def search_albums(self, query: str, limit: int = 50) -> List[Album]:
        """Search albums by title or artist"""

        title_results = await self._search_albums_by_field("title", query, limit)

        artist_results = await self._search_albums_by_artist(query, limit)

        all_albums = {}
        for album in title_results + artist_results:
            all_albums[album.id] = album

        return list(all_albums.values())[:limit]

    async def get_albums_by_artist(
        self, artist_name: str, limit: int = 50
    ) -> List[Album]:
        """Get all albums by a specific artist"""
        query = (
            self.db.collection(self.collection_name)
            .where(filter=FieldFilter("artist_names", "array_contains", artist_name))
            .order_by("release_date", direction="DESCENDING")
            .limit(limit)
        )

        docs = query.stream()
        albums = []
        for doc in docs:
            album_data = doc.to_dict()
            album_data["id"] = doc.id

            album_stats = await self._calculate_album_stats(doc.id)
            album_data.update(album_stats)

            albums.append(Album(**album_data))

        return albums

    async def get_recent_albums(self, limit: int = 20) -> List[Album]:
        """Get recently added albums"""
        query = (
            self.db.collection(self.collection_name)
            .order_by("created_at", direction="DESCENDING")
            .limit(limit)
        )

        docs = query.stream()
        albums = []
        for doc in docs:
            album_data = doc.to_dict()
            album_data["id"] = doc.id

            album_stats = await self._calculate_album_stats(doc.id)
            album_data.update(album_stats)

            albums.append(Album(**album_data))

        return albums

    async def get_popular_albums(self, limit: int = 20) -> List[Album]:
        """Get popular albums based on song play counts"""

        albums_query = self.db.collection(self.collection_name)
        albums_docs = albums_query.stream()

        album_popularity = []
        for doc in albums_docs:
            album_data = doc.to_dict()
            album_data["id"] = doc.id

            total_plays = await self._get_album_total_plays(doc.id)
            popularity_score = total_plays

            album_stats = await self._calculate_album_stats(doc.id)
            album_data.update(album_stats)

            album_popularity.append((Album(**album_data), popularity_score))

        album_popularity.sort(key=lambda x: x[1], reverse=True)
        return [album for album, _ in album_popularity[:limit]]

    async def _get_album_by_title_and_artists(
        self, title: str, artist_names: List[str]
    ) -> Optional[Album]:
        """Check if album exists with same title and artists"""
        query = self.db.collection(self.collection_name).where(
            filter=FieldFilter("title", "==", title)
        )

        docs = query.stream()
        for doc in docs:
            album_data = doc.to_dict()
            if set(album_data.get("artist_names", [])) == set(artist_names):
                album_data["id"] = doc.id
                return Album(**album_data)
        return None

    async def _calculate_album_stats(self, album_id: str) -> Dict[str, Any]:
        """Calculate album statistics from its songs"""
        songs_collection = self.db.collection("songs")
        songs_query = songs_collection.where(
            filter=FieldFilter("album_id", "==", album_id)
        )

        songs_docs = songs_query.stream()
        song_count = 0
        total_duration = 0

        for doc in songs_docs:
            song_data = doc.to_dict()
            song_count += 1
            total_duration += song_data.get("duration", 0)

        return {"song_count": song_count, "total_duration": total_duration}

    async def _get_album_total_plays(self, album_id: str) -> int:
        """Get total play count for all songs in album"""
        songs_collection = self.db.collection("songs")
        songs_query = songs_collection.where(
            filter=FieldFilter("album_id", "==", album_id)
        )

        songs_docs = songs_query.stream()
        total_plays = 0

        for doc in songs_docs:
            song_data = doc.to_dict()
            total_plays += song_data.get("play_count", 0)

        return total_plays

    async def _search_albums_by_field(
        self, field: str, query: str, limit: int
    ) -> List[Album]:
        """Search albums by a specific field"""

        query_lower = query.lower()

        collection = self.db.collection(self.collection_name)
        docs = (
            collection.order_by(field)
            .start_at([query_lower])
            .end_at([query_lower + "\uf8ff"])
            .limit(limit)
            .stream()
        )

        albums = []
        for doc in docs:
            album_data = doc.to_dict()
            album_data["id"] = doc.id

            album_stats = await self._calculate_album_stats(doc.id)
            album_data.update(album_stats)

            albums.append(Album(**album_data))

        return albums

    async def _search_albums_by_artist(
        self, artist_query: str, limit: int
    ) -> List[Album]:
        """Search albums by artist name"""

        collection = self.db.collection(self.collection_name)
        docs = collection.stream()

        albums = []
        query_lower = artist_query.lower()

        for doc in docs:
            album_data = doc.to_dict()
            artist_names = album_data.get("artist_names", [])

            if any(query_lower in artist.lower() for artist in artist_names):
                album_data["id"] = doc.id

                album_stats = await self._calculate_album_stats(doc.id)
                album_data.update(album_stats)

                albums.append(Album(**album_data))

                if len(albums) >= limit:
                    break

        return albums
