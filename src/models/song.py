from datetime import datetime
from typing import List, Optional

from sqlmodel import Field, SQLModel


class Song(SQLModel, table=True):
    """Model for a song in the database"""

    id: Optional[str] = Field(default=None, primary_key=True)
    path: str = Field(index=True)
    cover: Optional[str] = Field(default=None)
    album_id: Optional[str] = Field(default=None, index=True)
    album_title: Optional[str] = Field(default=None)
    year: Optional[int] = Field(default=None)
    title: str = Field(index=True)
    track_number: int = Field(default=0)
    track_total: int = Field(default=0)
    duration: Optional[int] = Field(default=None)
    genres: Optional[str] = Field(default="")
    disc_number: int = Field(default=0)
    total_disc: int = Field(default=0)
    lyrics: Optional[str] = Field(default=None)
    rating: Optional[float] = Field(default=None)
    artist_names: Optional[str] = Field(default="")
    play_count: int = Field(default=0)
    likes: int = Field(default=0)
    created_at: Optional[datetime] = Field(default=None)
    updated_at: Optional[datetime] = Field(default=None)

    def get_genres(self) -> List[str]:
        """Get genres as a list"""
        if self.genres:
            return (
                self.genres.split(",") if isinstance(self.genres, str) else self.genres
            )
        return []

    def get_artists(self) -> List[str]:
        """Get artists as a list"""
        if self.artist_names:
            return (
                self.artist_names.split(",")
                if isinstance(self.artist_names, str)
                else self.artist_names
            )
        return []


class SongCreateRequest(SQLModel):
    """Request model for creating a song"""

    title: str
    artist_names: List[str] = Field(default_factory=list)
    album_id: Optional[str] = Field(default=None)
    album_title: Optional[str] = Field(default=None)
    year: Optional[int] = Field(default=None)
    track_number: int = Field(default=0)
    track_total: int = Field(default=0)
    duration: Optional[int] = Field(default=None)
    genres: List[str] = Field(default_factory=list)
    disc_number: int = Field(default=0)
    total_disc: int = Field(default=0)
    lyrics: Optional[str] = Field(default=None)
    rating: Optional[float] = Field(default=None)
    path: str
    cover: Optional[str] = Field(default=None)


class SongUpdateRequest(SQLModel):
    """Request model for updating a song"""

    title: Optional[str] = Field(default=None)
    artist_names: Optional[List[str]] = Field(default=None)
    album_id: Optional[str] = Field(default=None)
    album_title: Optional[str] = Field(default=None)
    year: Optional[int] = Field(default=None)
    track_number: Optional[int] = Field(default=None)
    track_total: Optional[int] = Field(default=None)
    duration: Optional[int] = Field(default=None)
    genres: Optional[List[str]] = Field(default=None)
    disc_number: Optional[int] = Field(default=None)
    total_disc: Optional[int] = Field(default=None)
    lyrics: Optional[str] = Field(default=None)
    rating: Optional[float] = Field(default=None)
    path: Optional[str] = Field(default=None)
    cover: Optional[str] = Field(default=None)


class SongResponse(SQLModel):
    """Response model for song data"""

    id: str
    title: str
    artist_names: List[str] = Field(default_factory=list)
    album_id: Optional[str] = Field(default=None)
    album_title: Optional[str] = Field(default=None)
    year: Optional[int] = Field(default=None)
    track_number: int = Field(default=0)
    track_total: int = Field(default=0)
    duration: Optional[int] = Field(default=None)
    genres: List[str] = Field(default_factory=list)
    disc_number: int = Field(default=0)
    total_disc: int = Field(default=0)
    lyrics: Optional[str] = Field(default=None)
    rating: Optional[float] = Field(default=None)
    path: str
    cover: Optional[str] = Field(default=None)
    play_count: int = Field(default=0)
    likes: int = Field(default=0)
    created_at: Optional[str] = Field(default=None)
    updated_at: Optional[str] = Field(default=None)


class SongSearchFilters(SQLModel):
    """Filters for song search"""

    genre: Optional[str] = Field(default=None)
    artist: Optional[str] = Field(default=None)
    year: Optional[int] = Field(default=None)
    album_id: Optional[str] = Field(default=None)
    album_title: Optional[str] = Field(default=None)


class SongPlayResponse(SQLModel):
    """Response model for song play recording"""

    message: str
    song_id: str


class SongFavoriteResponse(SQLModel):
    """Response model for favorite toggle"""

    message: str
    is_favorite: bool


class SongListResponse(SQLModel):
    """Response model for song lists"""

    songs: List[SongResponse] = Field(default_factory=list)


class SongDeleteResponse(SQLModel):
    """Response model for song deletion"""

    message: str
    id: str
