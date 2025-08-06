import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException

from ..auth.dependencies import get_current_user
from ..models.home import (
    ContinueListeningItem,
    ContinueListeningResponse,
    HomeScreenData,
    RecentListeningItem,
    RecentListeningResponse,
    TopMixesResponse,
    TopMixItem,
    UserStats,
)
from ..models.song import SongListResponse, SongResponse
from ..services.home_service import home_service

router = APIRouter(prefix="/home", tags=["home"])
logger = logging.getLogger(__name__)


def get_greeting_message():
    """Generate greeting message based on time of day"""
    current_hour = datetime.now().hour

    if 5 <= current_hour < 12:
        return "Good morning!"
    elif 12 <= current_hour < 17:
        return "Good afternoon!"
    elif 17 <= current_hour < 22:
        return "Good evening!"
    else:
        return "Welcome back!"


@router.get("/", response_model=HomeScreenData)
async def get_home_screen_data(
    user_id: str = Depends(get_current_user),
):
    """
    Get all data needed for the home screen
    """
    try:
        continue_listening_data = await home_service.get_continue_listening(user_id, 6)
        top_mixes_data = await home_service.get_top_mixes(user_id, 4)
        recent_listening_data = await home_service.get_recent_listening(user_id, 6)
        user_stats_data = await home_service.get_user_stats(user_id)

        continue_listening = [
            ContinueListeningItem(**item) for item in continue_listening_data
        ]
        top_mixes = [TopMixItem(**item) for item in top_mixes_data]
        recent_listening = [
            RecentListeningItem(**item) for item in recent_listening_data
        ]
        user_stats = UserStats(**user_stats_data)

        return HomeScreenData(
            user_stats=user_stats,
            continue_listening=continue_listening,
            top_mixes=top_mixes,
            recent_listening=recent_listening,
            greeting_message=get_greeting_message(),
            user_display_name="Music Lover",
        )

    except Exception as e:
        logger.error(f"Error getting home screen data: {e}", stack_info=True)
        raise HTTPException(
            status_code=500, detail=f"Failed to get home screen data: {str(e)}"
        )


@router.get("/continue-listening", response_model=ContinueListeningResponse)
async def get_continue_listening(
    limit: int = 6, user_id: str = Depends(get_current_user)
):
    """
    Get continue listening items
    """
    try:
        data = await home_service.get_continue_listening(user_id, limit)
        items = [ContinueListeningItem(**item) for item in data]
        return ContinueListeningResponse(
            items=items,
            total_count=len(items),
        )

    except Exception as e:
        logger.error(f"Error getting continue listening: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get continue listening: {str(e)}"
        )


@router.get("/top-mixes", response_model=TopMixesResponse)
async def get_top_mixes(limit: int = 4, user_id: str = Depends(get_current_user)):
    """
    Get user's top mixes
    """
    try:
        data = await home_service.get_top_mixes(user_id, limit)
        items = [TopMixItem(**item) for item in data]
        return TopMixesResponse(
            items=items,
            total_count=len(items),
        )

    except Exception as e:
        logger.error(f"Error getting top mixes: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get top mixes: {str(e)}"
        )


@router.get("/recent-listening", response_model=RecentListeningResponse)
async def get_recent_listening(
    limit: int = 6, user_id: str = Depends(get_current_user)
):
    """
    Get recent listening history
    """
    try:
        data = await home_service.get_recent_listening(user_id, limit)
        items = [RecentListeningItem(**item) for item in data]
        return RecentListeningResponse(
            items=items,
            total_count=len(items),
        )

    except Exception as e:
        logger.error(f"Error getting recent listening: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get recent listening: {str(e)}"
        )


@router.get("/stats", response_model=UserStats)
async def get_user_stats(user_id: str = Depends(get_current_user)):
    """
    Get user statistics
    """
    try:
        data = await home_service.get_user_stats(user_id)
        return UserStats(**data)

    except Exception as e:
        logger.error(f"Error getting user stats: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get user stats: {str(e)}"
        )


@router.get("/recommend", response_model=SongListResponse)
async def get_recommended_songs(limit: int = 20):
    """
    Get random recommended songs from the database
    """
    try:
        if limit <= 0 or limit > 100:
            raise HTTPException(
                status_code=400, detail="Limit must be between 1 and 100"
            )

        data = await home_service.get_recommended_songs(limit)

        songs = []
        for song_data in data:
            song_response = SongResponse(
                id=song_data.get("id", ""),
                title=song_data.get("title", ""),
                artist_names=song_data.get("artists", []),
                album_id=song_data.get("album_id"),
                album_title=song_data.get("album"),
                year=song_data.get("year"),
                track_number=song_data.get("track_number", 0),
                track_total=song_data.get("track_total", 0),
                duration=song_data.get("duration"),
                genres=song_data.get("genres", []),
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
            songs.append(song_response)

        return SongListResponse(songs=songs)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting recommended songs: {e}")
        raise HTTPException(
            status_code=500, detail=f"Failed to get recommended songs: {str(e)}"
        )
