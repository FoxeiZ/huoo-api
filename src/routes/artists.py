from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from src.auth.dependencies import get_current_user
from src.models.artist import (
    ArtistCreateRequest,
    ArtistResponse,
    ArtistUpdateRequest,
    ArtistWithDetailsResponse,
)
from src.services.artist_service import ArtistService

router = APIRouter(prefix="/artists", tags=["artists"])


@router.post("/", response_model=ArtistResponse)
async def create_artist(
    artist_data: ArtistCreateRequest, user_id: str = Depends(get_current_user)
):
    """Create a new artist"""
    artist_service = ArtistService()
    artist = await artist_service.create_artist(artist_data, user_id)
    return ArtistResponse(**artist.dict())


@router.get("/", response_model=List[ArtistResponse])
async def get_artists(
    limit: int = Query(50, le=100, description="Number of artists to return"),
    offset: int = Query(0, ge=0, description="Number of artists to skip"),
    genre: Optional[str] = Query(None, description="Filter by genre"),
    has_albums: Optional[bool] = Query(
        None, description="Filter by whether artist has albums"
    ),
    user_id: str = Depends(get_current_user),
):
    """Get artists with optional filters"""
    artist_service = ArtistService()
    artists = await artist_service.get_artists(
        limit=limit, offset=offset, genre=genre, has_albums=has_albums
    )
    return [ArtistResponse(**artist.dict()) for artist in artists]


@router.get("/search", response_model=List[ArtistResponse])
async def search_artists(
    q: str = Query(..., description="Search query"),
    limit: int = Query(50, le=100, description="Number of results to return"),
    user_id: str = Depends(get_current_user),
):
    """Search artists by name"""
    artist_service = ArtistService()
    artists = await artist_service.search_artists(q, limit)
    return [ArtistResponse(**artist.dict()) for artist in artists]


@router.get("/popular", response_model=List[ArtistResponse])
async def get_popular_artists(
    limit: int = Query(20, le=50, description="Number of artists to return"),
    user_id: str = Depends(get_current_user),
):
    """Get popular artists based on play counts"""
    artist_service = ArtistService()
    artists = await artist_service.get_popular_artists(limit)
    return [ArtistResponse(**artist.dict()) for artist in artists]


@router.get("/recent", response_model=List[ArtistResponse])
async def get_recent_artists(
    limit: int = Query(20, le=50, description="Number of artists to return"),
    user_id: str = Depends(get_current_user),
):
    """Get recently added artists"""
    artist_service = ArtistService()
    artists = await artist_service.get_recent_artists(limit)
    return [ArtistResponse(**artist.dict()) for artist in artists]


@router.get("/genre/{genre}", response_model=List[ArtistResponse])
async def get_artists_by_genre(
    genre: str,
    limit: int = Query(50, le=100, description="Number of artists to return"),
    user_id: str = Depends(get_current_user),
):
    """Get artists by genre"""
    artist_service = ArtistService()
    artists = await artist_service.get_artists_by_genre(genre, limit)
    return [ArtistResponse(**artist.dict()) for artist in artists]


@router.get("/{artist_id}", response_model=ArtistResponse)
async def get_artist(artist_id: str, user_id: str = Depends(get_current_user)):
    """Get artist by ID"""
    artist_service = ArtistService()
    artist = await artist_service.get_artist(artist_id)
    if not artist:
        raise HTTPException(status_code=404, detail="Artist not found")
    return ArtistResponse(**artist.dict())


@router.get("/{artist_id}/details", response_model=ArtistWithDetailsResponse)
async def get_artist_with_details(
    artist_id: str, user_id: str = Depends(get_current_user)
):
    """Get artist with albums and top songs"""
    artist_service = ArtistService()
    artist_with_details = await artist_service.get_artist_with_details(artist_id)
    if not artist_with_details:
        raise HTTPException(status_code=404, detail="Artist not found")
    return ArtistWithDetailsResponse(**artist_with_details)


@router.put("/{artist_id}", response_model=ArtistResponse)
async def update_artist(
    artist_id: str,
    artist_data: ArtistUpdateRequest,
    user_id: str = Depends(get_current_user),
):
    """Update an artist"""
    artist_service = ArtistService()
    artist = await artist_service.update_artist(artist_id, artist_data, user_id)
    if not artist:
        raise HTTPException(status_code=404, detail="Artist not found")
    return ArtistResponse(**artist.dict())


@router.delete("/{artist_id}")
async def delete_artist(artist_id: str, user_id: str = Depends(get_current_user)):
    """Delete an artist"""
    artist_service = ArtistService()
    success = await artist_service.delete_artist(artist_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Artist not found")
    return {"message": "Artist deleted successfully"}
