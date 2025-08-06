from datetime import datetime
from typing import List, Literal, Optional

from sqlmodel import Field, SQLModel

from .song import SongResponse


class SongSearchResult(SQLModel):
    id: str = Field(nullable=True)
    title: str = Field(index=True)
    artist: Optional[str] = Field(default=None, index=True)
    album: Optional[str] = Field(default=None, index=True)
    duration: Optional[int] = Field(default=None, index=True)
    path: str = Field(index=True)
    genre: Optional[str] = Field(default=None, index=True)
    year: Optional[int] = Field(default=None, index=True)
    track_number: Optional[int] = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    cover: Optional[str] = Field(default=None)
    genres: List[str] = Field(default_factory=list)


class ArtistSearchResult(SQLModel):
    id: str = Field(nullable=True)
    name: str = Field(index=True)
    songs: List[SongResponse] = Field(default_factory=list)
    song_count: int = Field(default=0)
    album_count: int = Field(default=0)
    genres: List[str] = Field(default_factory=list)
    first_seen: Optional[datetime] = Field(default=None)
    cover: Optional[str] = Field(default=None)


class AlbumSearchResult(SQLModel):
    id: str = Field(nullable=True)
    title: str = Field(index=True)
    artist: Optional[str] = Field(default=None, index=True)
    year: Optional[int] = Field(default=None, index=True)
    songs: List[SongResponse] = Field(default_factory=list)
    song_count: int = Field(default=0)
    total_duration: Optional[int] = Field(default=None)
    genres: List[str] = Field(default_factory=list)
    cover: Optional[str] = Field(default=None)


class SearchResponse(SQLModel):
    query: str = Field(index=True)
    total_results: int = Field(default=0)
    page: int = Field(default=1)
    limit: int = Field(default=20)
    search_type: Optional[str] = Field(default=None)
    songs: List[SongSearchResult] = Field(default_factory=list)
    artists: List[ArtistSearchResult] = Field(default_factory=list)
    albums: List[AlbumSearchResult] = Field(default_factory=list)
    execution_time_ms: float = Field(default=0.0)


class SearchSuggestion(SQLModel):
    text: str = Field(index=True)
    is_exact_match: bool = Field(default=False)
    type: Literal["artist", "album", "song", "genre"] = Field(
        default="song",
    )
    count: int = Field(default=0)


class SearchSuggestionsResponse(SQLModel):
    query: str = Field(index=True)
    suggestions: List[SearchSuggestion] = Field(default_factory=list)
