from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth.dependencies import get_current_user
from src.models.album import (
    AlbumCreateRequest,
    AlbumResponse,
    AlbumUpdateRequest,
    AlbumWithSongsResponse,
)
from src.services.album_service import AlbumService

router = APIRouter(prefix="/albums", tags=["albums"])


@router.post("/", response_model=AlbumResponse)
async def create_album(
    album_data: AlbumCreateRequest, user_id: str = Depends(get_current_user)
):
    """Create a new album"""
    album_service = AlbumService()
    album = await album_service.create_album(album_data, user_id)
    return AlbumResponse(**album.dict())


@router.get("/", response_model=List[AlbumResponse])
async def get_albums(
    limit: int = Query(50, le=100, description="Number of albums to return"),
    offset: int = Query(0, ge=0, description="Number of albums to skip"),
    artist: Optional[str] = Query(None, description="Filter by artist name"),
    year: Optional[int] = Query(None, description="Filter by release year"),
    genre: Optional[str] = Query(None, description="Filter by genre"),
    user_id: str = Depends(get_current_user),
):
    """Get albums with optional filters"""
    album_service = AlbumService()
    albums = await album_service.get_albums(
        limit=limit, offset=offset, artist=artist, year=year, genre=genre
    )
    return [AlbumResponse(**album.dict()) for album in albums]


@router.get("/search", response_model=List[AlbumResponse])
async def search_albums(
    q: str = Query(..., description="Search query"),
    limit: int = Query(50, le=100, description="Number of results to return"),
    user_id: str = Depends(get_current_user),
):
    """Search albums by title or artist"""
    album_service = AlbumService()
    albums = await album_service.search_albums(q, limit)
    return [AlbumResponse(**album.dict()) for album in albums]


@router.get("/popular", response_model=List[AlbumResponse])
async def get_popular_albums(
    limit: int = Query(20, le=50, description="Number of albums to return"),
    user_id: str = Depends(get_current_user),
):
    """Get popular albums based on play counts"""
    album_service = AlbumService()
    albums = await album_service.get_popular_albums(limit)
    return [AlbumResponse(**album.dict()) for album in albums]


@router.get("/recent", response_model=List[AlbumResponse])
async def get_recent_albums(
    limit: int = Query(20, le=50, description="Number of albums to return"),
    user_id: str = Depends(get_current_user),
):
    """Get recently added albums"""
    album_service = AlbumService()
    albums = await album_service.get_recent_albums(limit)
    return [AlbumResponse(**album.dict()) for album in albums]


@router.get("/artist/{artist_name}", response_model=List[AlbumResponse])
async def get_albums_by_artist(
    artist_name: str,
    limit: int = Query(50, le=100, description="Number of albums to return"),
    user_id: str = Depends(get_current_user),
):
    """Get all albums by a specific artist"""
    album_service = AlbumService()
    albums = await album_service.get_albums_by_artist(artist_name, limit)
    return [AlbumResponse(**album.dict()) for album in albums]


@router.get("/{album_id}", response_model=AlbumResponse)
async def get_album(album_id: str, user_id: str = Depends(get_current_user)):
    """Get album by ID"""
    album_service = AlbumService()
    album = await album_service.get_album(album_id)
    if not album:
        raise HTTPException(status_code=404, detail="Album not found")
    return AlbumResponse(**album.dict())


@router.get("/{album_id}/details", response_model=AlbumWithSongsResponse)
async def get_album_with_songs(album_id: str, user_id: str = Depends(get_current_user)):
    """Get album with its songs"""
    album_service = AlbumService()
    album_with_songs = await album_service.get_album_with_songs(album_id)
    if not album_with_songs:
        raise HTTPException(status_code=404, detail="Album not found")
    return AlbumWithSongsResponse(**album_with_songs)


@router.put("/{album_id}", response_model=AlbumResponse)
async def update_album(
    album_id: str,
    album_data: AlbumUpdateRequest,
    user_id: str = Depends(get_current_user),
):
    """Update an album"""
    album_service = AlbumService()
    album = await album_service.update_album(album_id, album_data, user_id)
    if not album:
        raise HTTPException(status_code=404, detail="Album not found")
    return AlbumResponse(**album.dict())


@router.delete("/{album_id}")
async def delete_album(album_id: str, user_id: str = Depends(get_current_user)):
    """Delete an album"""
    album_service = AlbumService()
    success = await album_service.delete_album(album_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Album not found")
    return {"message": "Album deleted successfully"}
