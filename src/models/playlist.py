from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field
from sqlmodel import SQLModel

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """Generic API response wrapper"""

    status: str = Field(..., description="Response status (success/error)")
    data: T = Field(..., description="Response data")
    message: Optional[str] = Field(None, description="Optional response message")


class APISuccessResponse(SQLModel):
    """API response for operations that only return status and message"""

    status: str = Field(default="success", description="Response status")
    message: str = Field(..., description="Response message")
    data: Optional[dict] = Field(None, description="Optional data")


class Song(SQLModel):
    """Model for a song in a playlist"""

    id: str
    title: str
    artist: str
    duration: str
    cover_url: Optional[str] = None


class PlaylistBase(SQLModel):
    """Base playlist model with common fields"""

    name: str = Field(..., min_length=1, max_length=100, description="Playlist name")
    description: Optional[str] = Field(
        None, max_length=500, description="Playlist description"
    )
    cover_url: Optional[str] = Field(None, description="URL to playlist cover image")
    is_public: Optional[bool] = Field(
        False, description="Whether the playlist is public"
    )


class PlaylistCreateRequest(PlaylistBase):
    """Model for creating a new playlist"""

    pass


class PlaylistResponse(PlaylistBase):
    """Model for playlist response data"""

    id: str
    song_count: int = Field(0, description="Number of songs in the playlist")
    duration: str = Field("0m", description="Total duration of all songs")
    created_at: str = Field(..., description="ISO timestamp when playlist was created")
    updated_at: str = Field(
        ..., description="ISO timestamp when playlist was last updated"
    )
    songs: List[Song] = Field(
        default_factory=list, description="List of songs in the playlist"
    )


class AddSongToPlaylistRequest(SQLModel):
    """Model for adding a song to a playlist"""

    song_id: str = Field(..., description="ID of the song to add to the playlist")


class PlaylistListResponse(SQLModel):
    """Model for paginated playlist list response"""

    playlists: List[PlaylistResponse]
    total: int = Field(..., description="Total number of playlists")
    limit: int = Field(..., description="Number of playlists per page")
    offset: int = Field(..., description="Offset for pagination")


class PlaylistAPIResponse(SQLModel):
    """Standard API response for single playlist operations"""

    status: str = Field(default="success")
    data: PlaylistResponse
    message: Optional[str] = None


class PlaylistListAPIResponse(SQLModel):
    """API response for playlist list operations"""

    status: str = Field(default="success")
    data: PlaylistListResponse


class PlaylistOperationResponse(SQLModel):
    """Response for playlist operations (create, update, delete)"""

    status: str = Field(default="success")
    message: str
    data: Optional[dict] = None


class SongOperationResponse(SQLModel):
    """Response for song operations in playlists"""

    status: str = Field(default="success")
    message: str
    data: dict
