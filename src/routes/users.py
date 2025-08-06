import logging

from fastapi import APIRouter, Depends, HTTPException

from ..auth.dependencies import get_current_user
from ..firebase_auth import FirebaseAuth
from ..models.user import (
    ProtectedResourceResponse,
    UserFavoriteSongsResponse,
    UserListeningHistoryResponse,
    UserResponse,
    UserStatsResponse,
)
from ..services.user_service import user_service

router = APIRouter(prefix="/users", tags=["users"])
logger = logging.getLogger(__name__)


@router.get("/me", response_model=UserResponse)
async def get_user_profile(current_user_id: str = Depends(get_current_user)):
    """
    Get the current user's profile
    """
    try:
        auth_user = await FirebaseAuth.get_user_by_uid(current_user_id)

        if not auth_user:
            raise HTTPException(status_code=404, detail="User not found")

        user_profile = await user_service.get_user_profile(current_user_id)

        if not user_profile:
            profile_data = {
                "email": auth_user.get("email"),
                "display_name": auth_user.get("display_name"),
                "photo_url": auth_user.get("photo_url"),
                "email_verified": auth_user.get("email_verified", False),
            }
            await user_service.create_user_profile(current_user_id, profile_data)
            user_profile = await user_service.get_user_profile(current_user_id)

        if not user_profile:
            raise HTTPException(
                status_code=500, detail="Failed to create or retrieve user profile"
            )

        return UserResponse(
            uid=current_user_id,
            email=user_profile.get("email"),
            display_name=user_profile.get("display_name"),
            photo_url=user_profile.get("photo_url"),
            email_verified=user_profile.get("email_verified", False),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching user profile: {str(e)}", stack_info=True)
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch user profile: {str(e)}"
        )


@router.get("/stats", response_model=UserStatsResponse)
async def get_user_stats(current_user_id: str = Depends(get_current_user)):
    """
    Get detailed user statistics
    """
    try:
        user_profile = await user_service.get_user_profile(current_user_id)

        if not user_profile:
            raise HTTPException(status_code=404, detail="User profile not found")

        stats = user_profile.get("stats", {})

        # Get favorite songs count from separate collection
        favorite_songs = await user_service.get_user_favorite_songs(current_user_id)
        favorite_songs_count = len(favorite_songs)

        return UserStatsResponse(
            total_listening_time=stats.get("total_listening_time", 0),
            total_songs_played=stats.get("total_songs_played", 0),
            total_playlists_created=stats.get("total_playlists_created", 0),
            favorite_songs_count=favorite_songs_count,
            favorite_artists_count=len(user_profile.get("favorite_artists", [])),
            favorite_albums_count=len(user_profile.get("favorite_albums", [])),
            listening_history_count=len(user_profile.get("listening_history", [])),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch user stats: {str(e)}"
        )


@router.get("/favorites/songs", response_model=UserFavoriteSongsResponse)
async def get_favorite_songs(current_user_id: str = Depends(get_current_user)):
    """
    Get user's favorite songs
    """
    try:
        # Get favorite songs from separate collection
        favorite_songs = await user_service.get_user_favorite_songs(current_user_id)
        favorite_song_ids = [fav["song_id"] for fav in favorite_songs]

        return UserFavoriteSongsResponse(
            favorite_songs=favorite_song_ids,
            total=len(favorite_song_ids),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch favorite songs: {str(e)}"
        )


@router.get("/favorites/songs/details")
async def get_favorite_songs_with_details(
    current_user_id: str = Depends(get_current_user),
):
    """
    Get user's favorite songs with full song details
    """
    try:
        favorite_songs_with_details = (
            await user_service.get_user_favorite_songs_with_details(current_user_id)
        )

        return {
            "favorite_songs": favorite_songs_with_details,
            "total": len(favorite_songs_with_details),
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to fetch favorite songs with details: {str(e)}",
        )


@router.get("/history", response_model=UserListeningHistoryResponse)
async def get_listening_history(current_user_id: str = Depends(get_current_user)):
    """
    Get user's listening history
    """
    try:
        listening_history = await user_service.get_listening_history(current_user_id)
        return UserListeningHistoryResponse(
            listening_history=listening_history,
            total=len(listening_history),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch listening history: {str(e)}"
        )


@router.get("/protected-resource", response_model=ProtectedResourceResponse)
async def get_protected_resource(
    current_user_id: str = Depends(get_current_user),
):
    """
    Example of a protected endpoint that requires authentication
    """
    try:
        auth_user = await FirebaseAuth.get_user_by_uid(current_user_id)

        return ProtectedResourceResponse(
            message="This is a protected resource",
            user_id=current_user_id,
            email=auth_user.get("email") if auth_user else None,
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to access protected resource: {str(e)}"
        )
