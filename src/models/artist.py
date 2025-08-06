from typing import List, Optional

from pydantic import Field
from sqlmodel import SQLModel


class Artist(SQLModel):
    """Model for an artist in the database"""

    id: Optional[str] = Field(default=None)
    name: str
    image_uri: Optional[str] = Field(default=None)
    bio: Optional[str] = Field(default=None)
    song_count: int = Field(default=0)
    album_count: int = Field(default=0)
    total_duration: int = Field(default=0)
    genres: List[str] = Field(default_factory=list)
    created_at: Optional[str] = Field(default=None)
    updated_at: Optional[str] = Field(default=None)


class ArtistCreateRequest(SQLModel):
    """Request model for creating an artist"""

    name: str
    image_uri: Optional[str] = Field(default=None)
    bio: Optional[str] = Field(default=None)


class ArtistUpdateRequest(SQLModel):
    """Request model for updating an artist"""

    name: Optional[str] = Field(default=None)
    image_uri: Optional[str] = Field(default=None)
    bio: Optional[str] = Field(default=None)


class ArtistResponse(SQLModel):
    """Response model for artist data"""

    id: str
    name: str
    image_uri: Optional[str] = Field(default=None)
    bio: Optional[str] = Field(default=None)
    song_count: int = Field(default=0)
    album_count: int = Field(default=0)
    total_duration: int = Field(default=0)
    genres: List[str] = Field(default_factory=list)
    created_at: Optional[str] = Field(default=None)
    updated_at: Optional[str] = Field(default=None)


class ArtistWithDetailsResponse(SQLModel):
    """Response model for artist with albums and songs"""

    id: str
    name: str
    image_uri: Optional[str] = Field(default=None)
    bio: Optional[str] = Field(default=None)
    song_count: int = Field(default=0)
    album_count: int = Field(default=0)
    total_duration: int = Field(default=0)
    genres: List[str] = Field(default_factory=list)
    albums: List[dict] = Field(default_factory=list)
    top_songs: List[dict] = Field(default_factory=list)
    created_at: Optional[str] = Field(default=None)
    updated_at: Optional[str] = Field(default=None)


class ArtistSearchFilters(SQLModel):
    """Filters for artist search"""

    genre: Optional[str] = Field(default=None)
    has_albums: Optional[bool] = Field(default=None)
