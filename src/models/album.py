from datetime import datetime
from typing import List, Optional

from pydantic import Field
from sqlmodel import SQLModel


class Album(SQLModel):
    """Model for an album in the database"""

    id: Optional[str] = Field(default=None)
    title: str
    cover_uri: Optional[str] = Field(default=None)
    release_date: Optional[datetime] = Field(default=None)
    artist_names: List[str] = Field(default_factory=list)
    song_count: int = Field(default=0)
    total_duration: int = Field(default=0)
    created_at: Optional[datetime] = Field(default=None)
    updated_at: Optional[datetime] = Field(default=None)


class AlbumCreateRequest(SQLModel):
    """Request model for creating an album"""

    title: str
    cover_uri: Optional[str] = Field(default=None)
    release_date: Optional[datetime] = Field(default=None)
    artist_names: List[str] = Field(default_factory=list)


class AlbumUpdateRequest(SQLModel):
    """Request model for updating an album"""

    title: Optional[str] = Field(default=None)
    cover_uri: Optional[str] = Field(default=None)
    release_date: Optional[datetime] = Field(default=None)
    artist_names: Optional[List[str]] = Field(default=None)


class AlbumResponse(SQLModel):
    """Response model for album data"""

    id: str
    title: str
    cover_uri: Optional[str] = Field(default=None)
    release_date: Optional[datetime] = Field(default=None)
    artist_names: List[str] = Field(default_factory=list)
    song_count: int = Field(default=0)
    total_duration: int = Field(default=0)
    created_at: Optional[str] = Field(default=None)
    updated_at: Optional[str] = Field(default=None)


class AlbumWithSongsResponse(SQLModel):
    """Response model for album with its songs"""

    id: str
    title: str
    cover_uri: Optional[str] = Field(default=None)
    release_date: Optional[datetime] = Field(default=None)
    artist_names: List[str] = Field(default_factory=list)
    song_count: int = Field(default=0)
    total_duration: int = Field(default=0)
    songs: List[dict] = Field(default_factory=list)
    created_at: Optional[str] = Field(default=None)
    updated_at: Optional[str] = Field(default=None)


class AlbumSearchFilters(SQLModel):
    """Filters for album search"""

    artist: Optional[str] = Field(default=None)
    year: Optional[int] = Field(default=None)
    genre: Optional[str] = Field(default=None)
