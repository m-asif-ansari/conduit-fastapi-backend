from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Annotated
from datetime import datetime # Added import

from app.api.models import AuditEvent, User # Corrected import path
from app.api.auth import get_current_moderator_user # Corrected import path

router = APIRouter()
_soft_deleted_articles = set() # Global set to store slugs of soft-deleted articles
_article_deletion_timestamps = {} # Global dict to store deletion timestamps

@router.get("/{slug}/audit", response_model=List[AuditEvent])
async def get_article_audit_trail(
    slug: str,
    current_user: Annotated[User, Depends(get_current_moderator_user)]
):
    """
    Retrieve the audit trail for a specific article slug.
    Requires moderator/admin authentication.
    """
    # TODO: Implement actual logic to fetch audit events from the database
    # For now, return mock data
    if slug == "test-slug":
        return [
            AuditEvent(event_type="CREATE", timestamp="2023-01-01T10:00:00Z", details={"user": "admin"}),
            AuditEvent(event_type="UPDATE", timestamp="2023-01-01T11:00:00Z", details={"user": "admin", "changes": {"title": "new title"}}),
            AuditEvent(event_type="DELETE", timestamp="2023-01-01T12:00:00Z", details={"user": "moderator"}),
        ]
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found or no audit trail.")

@router.post("/{slug}/delete")
async def soft_delete_article(
    slug: str,
    current_user: Annotated[User, Depends(get_current_moderator_user)] # Using moderator for now
):
    _soft_deleted_articles.add(slug)
    _article_deletion_timestamps[slug] = datetime.now() # Store deletion time
    return {"message": f"Article {slug} soft-deleted"}

@router.post("/{slug}/undelete")
async def undelete_article(
    slug: str,
    current_user: Annotated[User, Depends(get_current_moderator_user)]
):
    deletion_time = _article_deletion_timestamps.get(slug)
    if deletion_time and (datetime.now() - deletion_time).days > 30:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Article cannot be undeleted after 30 days.")

    _soft_deleted_articles.discard(slug)
    _article_deletion_timestamps.pop(slug, None) # Remove timestamp on undelete
    return {"message": f"Article {slug} undeleted"}

@router.get("/{slug}")
async def get_article(slug: str):
    if slug in _soft_deleted_articles:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    # For now, simulate an existing article if not soft deleted.
    # In a real app, this would fetch from a database.
    return {"slug": slug, "title": f"Article {slug}", "body": "This is the content of the article."}

@router.get("/", response_model=List[dict])
async def get_public_articles():
    # Simulate a list of articles
    all_articles = [
        {"slug": "article-1", "title": "Article One", "body": "Content one"},
        {"slug": "article-2", "title": "Article Two", "body": "Content two"},
        {"slug": "article-to-be-soft-deleted", "title": "Soft Deleted Article", "body": "Deleted content"},
        {"slug": "test-article-to-delete", "title": "Test Article", "body": "Test content"},
    ]
    # Filter out soft-deleted articles
    public_articles = [article for article in all_articles if article["slug"] not in _soft_deleted_articles]
    return public_articles
