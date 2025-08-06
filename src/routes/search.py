"""
Search API endpoints for the Huoo music player
This file contains the search models and routes for FastAPI
"""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query

from ..auth.dependencies import get_current_user
from ..models.search import (
    SearchResponse,
    SearchSuggestion,
    SearchSuggestionsResponse,
)
from ..services.search_service import search_service

router = APIRouter(prefix="/search", tags=["search"])
logger = logging.getLogger(__name__)


@router.get("/", response_model=SearchResponse)
async def search_content(
    q: str = Query(..., description="Search query"),
    limit: int = Query(20, ge=1, le=50, description="Number of results per category"),
    type: str = Query(
        None,
        description="Type of content to search (songs, artists, albums, playlists, all)",
    ),
    user_id: str = Depends(get_current_user),
):
    """
    Search across songs, artists, albums, and playlists
    """
    try:
        await search_service.save_search_query(user_id, q)
        return await search_service.search_all(q, limit, type)

    except Exception as e:
        logger.error(f"Error searching content: {str(e)}", stack_info=True)
        raise HTTPException(
            status_code=500, detail=f"Failed to search content: {str(e)}"
        )


@router.get("/suggestions", response_model=SearchSuggestionsResponse)
async def get_search_suggestions(
    q: str = Query(..., description="Partial search query"),
    limit: int = Query(10, ge=1, le=20, description="Number of suggestions"),
    user_id: str = Depends(get_current_user),
):
    """
    Get search suggestions based on partial query
    """
    try:
        suggestions = await search_service.get_search_suggestions(q, limit)

        return SearchSuggestionsResponse(
            query=q,
            suggestions=[
                SearchSuggestion(text=suggestion) for suggestion in suggestions
            ],
        )
    except Exception as e:
        logger.error(f"Error getting search suggestions: {str(e)}", stack_info=True)
        raise HTTPException(
            status_code=500, detail=f"Failed to get search suggestions: {str(e)}"
        )


@router.get("/trending", response_model=List[str])
async def get_trending_searches(
    limit: int = Query(10, ge=1, le=20, description="Number of trending searches"),
    user_id: str = Depends(get_current_user),
):
    """
    Get trending search terms
    """
    try:
        trending = await search_service.get_trending_searches(limit)

        return trending
    except Exception as e:
        logger.error(f"Error getting trending searches: {str(e)}", stack_info=True)
        raise HTTPException(
            status_code=500, detail=f"Failed to get trending searches: {str(e)}"
        )
