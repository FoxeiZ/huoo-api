import logging

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth.dependencies import get_current_user
from ..models.playlist import (
    AddSongToPlaylistRequest,
    PlaylistAPIResponse,
    PlaylistCreateRequest,
    PlaylistListResponse,
    PlaylistOperationResponse,
    PlaylistResponse,
    SongOperationResponse,
)
from ..services.playlist_service import PlaylistService

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/playlists", response_model=PlaylistListResponse)
async def get_playlists(
    user_id: str = Depends(get_current_user),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """
    Get user's playlists with pagination
    """
    try:
        result = await PlaylistService().get_user_playlists(user_id, limit, offset)

        playlist_responses = [
            PlaylistResponse(**playlist) for playlist in result["playlists"]
        ]

        playlist_list = PlaylistListResponse(
            playlists=playlist_responses,
            total=result["total"],
            limit=result["limit"],
            offset=result["offset"],
        )

        return playlist_list
    except Exception as e:
        logger.error(f"Error fetching playlists: {str(e)}", stack_info=True)
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch playlists: {str(e)}"
        )


@router.get("/playlists/{playlist_id}", response_model=PlaylistAPIResponse)
async def get_playlist(playlist_id: str, user_id: str = Depends(get_current_user)):
    """
    Get a specific playlist by ID
    """
    try:
        playlist = await PlaylistService().get_playlist_by_id(playlist_id, user_id)

        if not playlist:
            raise HTTPException(status_code=404, detail="Playlist not found")

        return PlaylistAPIResponse(status="success", data=PlaylistResponse(**playlist))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch playlist: {str(e)}"
        )


@router.post("/playlists", response_model=PlaylistAPIResponse)
async def create_playlist(
    request: PlaylistCreateRequest, user_id: str = Depends(get_current_user)
):
    """
    Create a new playlist
    """
    try:
        playlist_data = {
            "name": request.name,
            "description": request.description or "",
            "cover_url": request.cover_url or "https://example.com/default-cover.jpg",
            "song_count": 0,
            "duration": "0m",
            "is_public": request.is_public or False,
        }

        playlist_id = await PlaylistService().create_playlist(user_id, playlist_data)

        created_playlist = await PlaylistService().get_playlist_by_id(
            playlist_id, user_id
        )

        if not created_playlist:
            raise HTTPException(
                status_code=500, detail="Failed to retrieve created playlist"
            )

        return PlaylistAPIResponse(
            status="success",
            data=PlaylistResponse(**created_playlist),
            message="Playlist created successfully",
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to create playlist: {str(e)}"
        )


@router.put("/playlists/{playlist_id}", response_model=PlaylistAPIResponse)
async def update_playlist(
    playlist_id: str,
    request: PlaylistCreateRequest,
    user_id: str = Depends(get_current_user),
):
    """
    Update an existing playlist
    """
    try:
        update_data = {
            "name": request.name,
            "description": request.description or "",
            "cover_url": request.cover_url or "",
            "is_public": request.is_public if request.is_public is not None else False,
        }

        updated_playlist = await PlaylistService().update_playlist(
            playlist_id, user_id, update_data
        )

        if not updated_playlist:
            raise HTTPException(status_code=404, detail="Playlist not found")

        return PlaylistAPIResponse(
            status="success",
            data=PlaylistResponse(**updated_playlist),
            message="Playlist updated successfully",
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to update playlist: {str(e)}"
        )


@router.delete("/playlists/{playlist_id}", response_model=PlaylistOperationResponse)
async def delete_playlist(playlist_id: str, user_id: str = Depends(get_current_user)):
    """
    Delete a playlist
    """
    try:
        success = await PlaylistService().delete_playlist(playlist_id, user_id)

        if not success:
            raise HTTPException(status_code=404, detail="Playlist not found")

        return PlaylistOperationResponse(
            status="success",
            message="Playlist deleted successfully",
            data={"id": playlist_id},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to delete playlist: {str(e)}"
        )


@router.post("/playlists/{playlist_id}/songs", response_model=SongOperationResponse)
async def add_song_to_playlist(
    playlist_id: str,
    request: AddSongToPlaylistRequest,
    user_id: str = Depends(get_current_user),
):
    """
    Add a song to a playlist
    """
    try:
        new_song = {
            "id": request.song_id,
            "title": f"Song {request.song_id}",
            "artist": f"Artist {request.song_id}",
            "duration": "3:30",
            "cover_url": f"https://example.com/covers/song{request.song_id}.jpg",
        }

        result = await PlaylistService().add_song_to_playlist(
            playlist_id, user_id, new_song
        )

        if not result:
            raise HTTPException(status_code=404, detail="Playlist not found")

        return SongOperationResponse(
            status="success",
            message="Song added to playlist successfully",
            data={"playlist_id": playlist_id, "song": new_song},
        )
    except ValueError as e:
        if "already exists" in str(e):
            raise HTTPException(
                status_code=400, detail="Song already exists in playlist"
            )
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to add song to playlist: {str(e)}"
        )


@router.delete(
    "/playlists/{playlist_id}/songs/{song_id}", response_model=SongOperationResponse
)
async def remove_song_from_playlist(
    playlist_id: str, song_id: str, user_id: str = Depends(get_current_user)
):
    """
    Remove a song from a playlist
    """
    try:
        removed_song = await PlaylistService().remove_song_from_playlist(
            playlist_id, song_id, user_id
        )

        if not removed_song:
            raise HTTPException(status_code=404, detail="Playlist or song not found")

        return SongOperationResponse(
            status="success",
            message="Song removed from playlist successfully",
            data={"playlist_id": playlist_id, "removed_song": removed_song},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to remove song from playlist: {str(e)}"
        )
