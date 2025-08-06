import logging
import os
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from ..auth.admin_dependencies import get_admin_user
from ..auth.dependencies import get_current_user
from ..models.song import (
    SongCreateRequest,
    SongDeleteResponse,
    SongFavoriteResponse,
    SongPlayResponse,
    SongResponse,
    SongUpdateRequest,
)
from ..services.song_service import song_service
from ..services.user_service import user_service

router = APIRouter(prefix="/songs", tags=["songs"])
logger = logging.getLogger(__name__)


def _dict_to_song_response(song: dict) -> SongResponse:
    """Convert a song dictionary to a SongResponse model."""
    return SongResponse(
        id=song.get("id", ""),
        title=song.get("title", ""),
        artist_names=song.get("artists", []),
        album_id=song.get("album_id"),
        album_title=song.get("album"),
        year=song.get("year"),
        track_number=song.get("track_number", 0),
        track_total=song.get("track_total", 0),
        duration=song.get("duration"),
        genres=song.get("genres", []),
        disc_number=song.get("disc_number", 0),
        total_disc=song.get("total_disc", 0),
        lyrics=song.get("lyrics"),
        rating=song.get("rating"),
        path=song.get("path", ""),
        cover=song.get("cover"),
        play_count=song.get("play_count", 0),
        likes=song.get("likes", 0),
        created_at=str(song.get("created_at")) if song.get("created_at") else None,
        updated_at=str(song.get("updated_at")) if song.get("updated_at") else None,
    )


@router.get("/", response_model=List[SongResponse])
async def get_songs(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    genre: Optional[str] = Query(None),
    artist: Optional[str] = Query(None),
    year: Optional[int] = Query(None),
    user_id: str = Depends(get_current_user),
):
    """
    Get songs with pagination and optional filters
    """
    try:
        filters = {}
        if genre:
            filters["genre"] = genre
        if artist:
            filters["artist"] = artist
        if year:
            filters["year"] = year

        result = await song_service.get_songs(
            limit, offset, raw_filters=filters if filters else None
        )

        return result
    except Exception as e:
        logger.error(f"Error fetching songs: {str(e)}", stack_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to fetch songs: {str(e)}")


@router.get("/{song_id}", response_model=SongResponse)
async def get_song(song_id: str, user_id: str = Depends(get_current_user)):
    """
    Get a specific song by ID
    """
    try:
        song = await song_service.get_song_by_id(song_id)

        if not song:
            raise HTTPException(status_code=404, detail="Song not found")

        return _dict_to_song_response(song)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch song: {str(e)}")


@router.post("/", response_model=SongResponse)
async def create_song(
    request: SongCreateRequest, admin_id: str = Depends(get_admin_user)
):
    """
    Create a new song (Admin only)
    """
    try:
        song_data = request.model_dump()
        song_id = await song_service.create_song(song_data)

        created_song = await song_service.get_song_by_id(song_id)
        if not created_song:
            raise HTTPException(status_code=404, detail="Song not found")

        return _dict_to_song_response(created_song)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create song: {str(e)}")


@router.put("/{song_id}", response_model=SongResponse)
async def update_song(
    song_id: str,
    request: SongUpdateRequest,
    admin_id: str = Depends(get_admin_user),
):
    """
    Update an existing song (Admin only)
    """
    try:
        update_data = {k: v for k, v in request.model_dump().items() if v is not None}

        if not update_data:
            raise HTTPException(status_code=400, detail="No update data provided")

        updated_song = await song_service.update_song(song_id, update_data)

        if not updated_song:
            raise HTTPException(status_code=404, detail="Song not found")

        return _dict_to_song_response(updated_song)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update song: {str(e)}")


@router.delete("/{song_id}", response_model=SongDeleteResponse)
async def delete_song(song_id: str, admin_id: str = Depends(get_admin_user)):
    """
    Delete a song (Admin only) - Soft delete
    """
    try:
        success = await song_service.delete_song(song_id)

        if not success:
            raise HTTPException(status_code=404, detail="Song not found")

        return SongDeleteResponse(message="Song deleted successfully", id=song_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete song: {str(e)}")


@router.post("/{song_id}/play", response_model=SongPlayResponse)
async def play_song(song_id: str, user_id: str = Depends(get_current_user)):
    """
    Record a song play (increment play count and add to user history)
    """
    try:
        await song_service.increment_play_count(song_id)

        await user_service.add_to_listening_history(user_id, song_id)

        return SongPlayResponse(message="Song play recorded", song_id=song_id)
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to record song play: {str(e)}"
        )


@router.post("/{song_id}/favorite", response_model=SongFavoriteResponse)
async def toggle_favorite_song(song_id: str, user_id: str = Depends(get_current_user)):
    """
    Toggle a song in user's favorites
    """
    try:
        result = await user_service.toggle_favorite_song(user_id, song_id)

        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["message"])

        return SongFavoriteResponse(
            message=f"Song {result['action']} favorites",
            is_favorite=result["is_favorite"],
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to toggle favorite: {str(e)}"
        )


@router.get("/popular/trending", response_model=List[SongResponse])
async def get_popular_songs(
    limit: int = Query(20, ge=1, le=50),
    user_id: str = Depends(get_current_user),
):
    """
    Get popular/trending songs based on play count
    """
    try:
        songs = await song_service.get_popular_songs(limit)

        return songs
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch popular songs: {str(e)}"
        )


@router.get("/recent/new", response_model=List[SongResponse])
async def get_recent_songs(
    limit: int = Query(20, ge=1, le=50),
    user_id: str = Depends(get_current_user),
):
    """
    Get recently added songs
    """
    try:
        songs = await song_service.get_recent_songs(limit)

        return [_dict_to_song_response(song) for song in songs]
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to fetch recent songs: {str(e)}"
        )


@router.post("/upload", response_model=SongResponse)
async def upload_song(
    title: str = Form(...),
    artists: str = Form(..., description="Comma-separated list of artists"),
    album: Optional[str] = Form(None),
    year: Optional[int] = Form(None),
    track_number: int = Form(0),
    track_total: int = Form(0),
    duration: Optional[int] = Form(None),
    genres: str = Form("", description="Comma-separated list of genres"),
    lyrics: Optional[str] = Form(None),
    rating: Optional[float] = Form(None),
    audio_file: UploadFile = File(..., description="Audio file (mp3, wav, flac, etc.)"),
    cover_image: Optional[UploadFile] = File(None, description="Album cover image"),
    admin_id: str = Depends(get_admin_user),
):
    """
    Upload a song with audio file and metadata (Admin only)
    Handles both file upload and metadata creation
    """
    song_path = None
    cover_path = None

    try:
        allowed_audio_types = [
            "audio/mpeg",
            "audio/wav",
            "audio/flac",
            "audio/mp4",
            "audio/ogg",
        ]
        if audio_file.content_type not in allowed_audio_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed: {', '.join(allowed_audio_types)}",
            )

        if not audio_file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")

        file_extension = os.path.splitext(audio_file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"

        upload_dir = Path("uploads")

        songs_dir = upload_dir / "songs"
        songs_dir.mkdir(parents=True, exist_ok=True)
        song_path = songs_dir / unique_filename
        with open(song_path, "wb") as buffer:
            content = await audio_file.read()
            buffer.write(content)

        cover_path = upload_dir / "covers"
        cover_path.mkdir(parents=True, exist_ok=True)
        if cover_image and cover_image.filename:
            allowed_image_types = ["image/jpeg", "image/png", "image/webp"]
            if cover_image.content_type in allowed_image_types:
                cover_extension = os.path.splitext(cover_image.filename)[1]
                cover_filename = f"{uuid.uuid4()}{cover_extension}"
                cover_path = cover_path / cover_filename

                with open(cover_path, "wb") as buffer:
                    cover_content = await cover_image.read()
                    buffer.write(cover_content)

        artists_list = [
            artist.strip() for artist in artists.split(",") if artist.strip()
        ]
        genres_list = [genre.strip() for genre in genres.split(",") if genre.strip()]

        song_data = {
            "title": title,
            "artists": artists_list,
            "album": album,
            "year": year,
            "track_number": track_number,
            "track_total": track_total,
            "duration": duration,
            "genres": genres_list,
            "lyrics": lyrics,
            "rating": rating,
            "path": str(song_path).replace("\\", "/"),
            "cover": str(cover_path).replace("\\", "/"),
        }

        song_id = await song_service.create_song(song_data)

        created_song = await song_service.get_song_by_id(song_id)

        return created_song

    except HTTPException:
        raise
    except Exception as e:
        try:
            if song_path and os.path.exists(song_path):
                os.remove(song_path)
            if cover_path and os.path.exists(cover_path):
                os.remove(cover_path)
        except Exception:
            pass

        logger.error(f"Error uploading song: {str(e)}", stack_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to upload song: {str(e)}")


@router.get("/file/{song_id}")
async def get_song_file(song_id: str):
    """
    Get the audio file for a song
    """
    try:
        song = await song_service.get_song_by_id(song_id)

        if not song:
            raise HTTPException(status_code=404, detail="Song not found")

        file_path = song.get("path")
        if not file_path or not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="Song file not found")

        return FileResponse(
            path=file_path,
            filename=os.path.basename(file_path),
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get song file: {str(e)}"
        )


@router.get("/cover/{cover_id}")
async def get_song_cover(cover_id: str):
    """
    Get the cover image for a song
    """
    try:
        cover_path = os.path.join("uploads/covers", cover_id)
        if not cover_path or not os.path.exists(cover_path):
            raise HTTPException(status_code=404, detail="Cover image not found")

        return FileResponse(
            path=cover_path,
            filename=os.path.basename(cover_path),
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Failed to get song cover: {str(e)}"
        )
