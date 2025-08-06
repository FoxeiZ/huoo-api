from datetime import datetime
from typing import List, Literal, Optional

from sqlmodel import Field, SQLModel

from .song import SongResponse


class ContinueListeningItem(SQLModel):
    id: str = Field(primary_key=True)
    title: str = Field(index=True)
    type: Literal["playlist", "album", "artist"] = Field(default="playlist")
    color: str = Field(default="#FFFFFF")
    image_url: Optional[str] = Field(default=None)
    last_played: datetime = Field(default_factory=datetime.now)
    is_new_release: bool = Field(default=False)
    progress_percentage: float = Field(default=0.0)


class TopMixItem(SQLModel):
    id: str = Field(primary_key=True)
    title: str = Field(index=True)
    description: Optional[str] = None
    color: str = Field(default="#FFFFFF")
    image_url: Optional[str] = Field(default=None)
    song_count: int = Field(default=0)
    total_duration: int = Field(default=0)
    songs: List[SongResponse] = Field(default_factory=list)


class RecentListeningItem(SQLModel):
    id: str = Field(primary_key=True)
    title: str = Field(index=True)
    artist: Optional[str] = Field(default=None)
    type: Literal["song", "album", "playlist"] = Field(default="song")
    color: str = Field(default="#FFFFFF")
    image_url: Optional[str] = Field(default=None)
    last_played: datetime = Field(default_factory=datetime.now)


class UserStats(SQLModel):
    total_songs: int = Field(default=0)
    total_artists: int = Field(default=0)
    total_albums: int = Field(default=0)
    total_playlists: int = Field(default=0)
    total_listening_time: int = Field(default=0)
    last_activity: Optional[datetime] = Field(default=None)


class HomeScreenData(SQLModel):
    user_stats: UserStats = Field(default_factory=UserStats)
    continue_listening: List[ContinueListeningItem] = Field(default_factory=list)
    top_mixes: List[TopMixItem] = Field(default_factory=list)
    recent_listening: List[RecentListeningItem] = Field(default_factory=list)
    greeting_message: str = Field(default="")
    user_display_name: Optional[str] = Field(default=None)


class ContinueListeningResponse(SQLModel):
    items: List[ContinueListeningItem] = Field(default_factory=list)
    total_count: int = Field(default=0)


class TopMixesResponse(SQLModel):
    items: List[TopMixItem] = Field(default_factory=list)
    total_count: int = Field(default=0)


class RecentListeningResponse(SQLModel):
    items: List[RecentListeningItem] = Field(default_factory=list)
    total_count: int = Field(default=0)
