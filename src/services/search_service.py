from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List

from google.cloud.firestore_v1.base_query import FieldFilter

from ..config.firebase import firebase_config
from ..models.search import (
    AlbumSearchResult,
    ArtistSearchResult,
    SearchResponse,
    SongSearchResult,
)
from ..models.song import SongResponse

if TYPE_CHECKING:
    from google.cloud.firestore_v1.base_document import DocumentSnapshot


class SearchService:
    def __init__(self):
        self.db = firebase_config.get_db()

    async def search_all(
        self, query: str, limit: int = 20, _type: str | None = None
    ) -> SearchResponse:
        """Search across songs, artists, albums, and playlists"""
        if not query:
            return SearchResponse(
                query=query,
                songs=[],
                artists=[],
                albums=[],
                total_results=0,
            )
        query = query.lower()

        songs = []
        artists = []
        albums = []

        if _type:
            if _type == "songs":
                songs = await self._search_songs(query, limit)
            elif _type == "artists":
                artists = await self._search_artists(query, limit)
            elif _type == "albums":
                albums = await self._search_albums(query, limit)
            elif _type == "playlists":
                pass
        else:
            songs = await self._search_songs(query, limit)
            artists = await self._search_artists(query, limit)
            albums = await self._search_albums(query, limit)

        total = len(songs) + len(artists) + len(albums)
        return SearchResponse(
            query=query,
            songs=songs,
            artists=artists,
            albums=albums,
            total_results=total,
        )

    async def _search_songs(self, query: str, limit: int) -> List[SongSearchResult]:
        """Search songs by title, artist, or album"""
        songs_query = self.db.collection("songs").where(
            filter=FieldFilter("is_active", "==", True)
        )

        songs = []
        doc: DocumentSnapshot
        for doc in songs_query.stream():
            song_data = doc.to_dict()
            if not song_data:
                continue

            title = (song_data.get("title") or "").lower()
            artists = [
                (artist or "").lower() for artist in song_data.get("artists", [])
            ]
            genres = [(genre or "").lower() for genre in song_data.get("genres", [])]
            album = (song_data.get("album") or "").lower()

            if (
                query in title
                or any(query in artist for artist in artists)
                or any(query in genre for genre in genres)
                or query in album
            ):
                song_result = SongSearchResult(
                    id=doc.id,
                    title=song_data.get("title", ""),
                    artist=(
                        ", ".join(song_data.get("artists", []))
                        if song_data.get("artists")
                        else None
                    ),
                    album=song_data.get("album"),
                    duration=song_data.get("duration"),
                    path=song_data.get("path", ""),
                    genre=(
                        song_data.get("genres", [None])[0]
                        if song_data.get("genres")
                        else None
                    ),
                    year=song_data.get("year"),
                    track_number=song_data.get("track_number"),
                    created_at=song_data.get("created_at", datetime.now()),
                    updated_at=song_data.get("updated_at", datetime.now()),
                    cover=song_data.get("cover"),
                    genres=song_data.get("genres", []),
                )
                songs.append(song_result)

                if len(songs) >= limit:
                    break

        return songs

    async def _search_artists(self, query: str, limit: int) -> List[ArtistSearchResult]:
        """Search and group songs by artist"""
        songs_query = self.db.collection("songs").where(
            filter=FieldFilter("is_active", "==", True)
        )

        artists_dict = {}
        doc: DocumentSnapshot
        for doc in songs_query.stream():
            song_data = doc.to_dict()
            if not song_data:
                continue

            song = SongResponse(
                id=song_data.get("id", ""),
                title=song_data.get("title", ""),
                artist_names=song_data.get("artists", []),
                album_id=song_data.get("album_id"),
                album_title=song_data.get("album"),
                year=song_data.get("year"),
                track_number=song_data.get("track_number", 0),
                track_total=song_data.get("track_total", 0),
                duration=song_data.get("duration"),
                genres=[],
                disc_number=song_data.get("disc_number", 0),
                total_disc=song_data.get("total_disc", 0),
                lyrics=song_data.get("lyrics"),
                rating=song_data.get("rating"),
                path=song_data.get("path", ""),
                cover=song_data.get("cover"),
                play_count=song_data.get("play_count", 0),
                likes=song_data.get("likes", 0),
                created_at=str(song_data.get("created_at"))
                if song_data.get("created_at")
                else None,
                updated_at=str(song_data.get("updated_at"))
                if song_data.get("updated_at")
                else None,
            )

            for artist in song_data.get("artists", []):
                artist_lower = artist.lower()
                if query in artist_lower:
                    if artist not in artists_dict:
                        artists_dict[artist] = ArtistSearchResult(
                            id=f"artist_{artist.replace(' ', '_').lower()}",
                            name=artist,
                            song_count=0,
                            album_count=0,
                            genres=[],
                            songs=[],
                        )
                    artists_dict[artist].song_count += 1
                    artists_dict[artist].songs.append(song)
                    if not artists_dict[artist].cover and song_data.get("cover"):
                        artists_dict[artist].cover = song_data.get("cover")

                    song_genres = song_data.get("genres", [])
                    if song_genres:
                        for genre in song_genres:
                            if genre not in artists_dict[artist].genres:
                                artists_dict[artist].genres.append(genre)

                if len(artists_dict) >= limit:
                    break

        artists = list(artists_dict.values())
        return artists

    async def _search_albums(self, query: str, limit: int) -> List[AlbumSearchResult]:
        """Search and group songs by album"""
        songs_query = self.db.collection("songs").where(
            filter=FieldFilter("is_active", "==", True)
        )

        albums_dict = {}
        doc: DocumentSnapshot
        for doc in songs_query.stream():
            song_data = doc.to_dict()
            if not song_data:
                continue

            song = SongResponse(
                id=song_data.get("id", ""),
                title=song_data.get("title", ""),
                artist_names=song_data.get("artists", []),
                album_id=song_data.get("album_id"),
                album_title=song_data.get("album"),
                year=song_data.get("year"),
                track_number=song_data.get("track_number", 0),
                track_total=song_data.get("track_total", 0),
                duration=song_data.get("duration"),
                genres=[],
                disc_number=song_data.get("disc_number", 0),
                total_disc=song_data.get("total_disc", 0),
                lyrics=song_data.get("lyrics"),
                rating=song_data.get("rating"),
                path=song_data.get("path", ""),
                cover=song_data.get("cover"),
                play_count=song_data.get("play_count", 0),
                likes=song_data.get("likes", 0),
                created_at=str(song_data.get("created_at"))
                if song_data.get("created_at")
                else None,
                updated_at=str(song_data.get("updated_at"))
                if song_data.get("updated_at")
                else None,
            )

            album = str(song_data.get("album")) or ""
            if album and query in album.lower():
                if album not in albums_dict:
                    albums_dict[album] = AlbumSearchResult(
                        id=f"album_{album.replace(' ', '_').lower()}",
                        title=album,
                        artist=song_data.get("artists", [None])[0],
                        year=song_data.get("year"),
                        song_count=0,
                        total_duration=0,
                        genres=[],
                        songs=[],
                        cover=song_data.get("cover"),
                    )

                albums_dict[album].song_count += 1
                albums_dict[album].songs.append(song)
                if not albums_dict[album].cover and song_data.get("cover"):
                    albums_dict[album].cover = song_data.get("cover")

                duration = song_data.get("duration", 0)
                if duration:
                    albums_dict[album].total_duration += duration

                song_genres = song_data.get("genres", [])
                if song_genres:
                    for genre in song_genres:
                        if genre not in albums_dict[album].genres:
                            albums_dict[album].genres.append(genre)

            if len(albums_dict) >= limit:
                break

        albums = list(albums_dict.values())
        return albums

    async def _search_playlists(self, query: str, limit: int) -> List[Dict[str, Any]]:
        """Search public playlists by name or description"""
        playlists_query = self.db.collection("playlists").where(
            filter=FieldFilter("is_public", "==", True)
        )

        playlists = []

        for doc in playlists_query.stream():
            playlist_data = doc.to_dict()
            if not playlist_data:
                continue

            name = playlist_data.get("name", "").lower()
            description = playlist_data.get("description", "").lower()

            if query in name or query in description:
                playlist_data["id"] = doc.id
                if "created_at" in playlist_data and playlist_data["created_at"]:
                    playlist_data["created_at"] = str(playlist_data["created_at"])
                if "updated_at" in playlist_data and playlist_data["updated_at"]:
                    playlist_data["updated_at"] = str(playlist_data["updated_at"])
                playlists.append(playlist_data)

        return playlists[:limit]

    async def get_search_suggestions(self, query: str, limit: int = 10) -> List[str]:
        """Get search suggestions based on partial query"""
        suggestions = set()
        query_lower = query.lower()

        songs_query = self.db.collection("songs").where(
            filter=FieldFilter("is_active", "==", True)
        )

        for doc in songs_query.stream():
            song_data = doc.to_dict()
            if not song_data:
                continue

            title = song_data.get("title", "")
            if title.lower().startswith(query_lower):
                suggestions.add(title)

            for artist in song_data.get("artists", []):
                if artist.lower().startswith(query_lower):
                    suggestions.add(artist)

            album = song_data.get("album", "")
            if album and album.lower().startswith(query_lower):
                suggestions.add(album)

        return list(suggestions)[:limit]

    async def get_trending_searches(self, limit: int = 10) -> List[str]:
        """Get trending search terms (mock data for now)"""

        trending = [
            "Pop music",
            "Rock classics",
            "Jazz standards",
            "Hip hop hits",
            "Electronic dance",
            "Country favorites",
            "R&B smooth",
            "Indie alternative",
            "Classical masterpieces",
            "World music",
        ]

        return trending[:limit]

    async def save_search_query(self, user_id: str, query: str) -> bool:
        """Save a search query for analytics (optional)"""
        try:
            search_ref = self.db.collection("search_analytics").document()
            search_doc = {
                "user_id": user_id,
                "query": query,
                "timestamp": datetime.utcnow(),
            }
            search_ref.set(search_doc)
            return True
        except Exception:
            return False


search_service = SearchService()
