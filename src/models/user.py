from typing import List, Optional

from sqlmodel import Field, SQLModel

from ..models.song import Song


class UserBase(SQLModel):
    email: Optional[str] = Field(index=True, nullable=True)
    display_name: Optional[str] = Field(nullable=True)
    photo_url: Optional[str] = Field(nullable=True)


class UserResponse(UserBase):
    uid: Optional[str] = Field(index=True, nullable=True)
    email_verified: Optional[bool] = Field(default=False, nullable=True)


class UserStatsResponse(SQLModel):
    """Response model for user statistics"""

    total_listening_time: int = Field(default=0)
    total_songs_played: int = Field(default=0)
    total_playlists_created: int = Field(default=0)
    favorite_songs_count: int = Field(default=0)
    favorite_artists_count: int = Field(default=0)
    favorite_albums_count: int = Field(default=0)
    listening_history_count: int = Field(default=0)


class UserFavoriteSongsResponse(SQLModel):
    """Response model for user's favorite songs"""

    favorite_songs: List[str] = Field(default_factory=list)
    total: int = Field(default=0)


class UserListeningHistoryResponse(SQLModel):
    """Response model for user's listening history"""

    listening_history: List[Song] = Field(default_factory=list)
    total: int = Field(default=0)


class ProtectedResourceResponse(SQLModel):
    """Response model for protected resource"""

    message: str
    user_id: str
    email: Optional[str] = Field(default=None)
