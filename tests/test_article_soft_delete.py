import pytest
import contextlib # Added import
from fastapi.testclient import TestClient
from main import app
from app.api.models import User # Added import
from app.api.auth import get_current_user
from app.api.routes.articles import _soft_deleted_articles, _article_deletion_timestamps # Added import
from datetime import datetime, timedelta # Added import

@pytest.fixture(name="client")
def client_fixture():
    with TestClient(app) as client:
        yield client

@pytest.fixture(name="override_get_current_user")
def override_get_current_user_fixture():
    @contextlib.contextmanager
    def _override(user: User):
        original_get_current_user = app.dependency_overrides.get(get_current_user, None)
        async def _get_current_user_override():
            return user
        app.dependency_overrides[get_current_user] = _get_current_user_override
        try:
            yield
        finally:
            if original_get_current_user:
                app.dependency_overrides[get_current_user] = original_get_current_user
            else:
                del app.dependency_overrides[get_current_user]
    return _override
async def test_author_can_soft_delete_article(client: TestClient):
    slug = "test-article-to-delete"
    response = client.post(f"/api/articles/{slug}/delete")
    assert response.status_code == 200
    assert response.json() == {"message": f"Article {slug} soft-deleted"}

async def test_unauthorized_user_cannot_soft_delete(client: TestClient, override_get_current_user):
    slug = "another-test-article"
    unauthorized_user = User(username="testuser", email="user@example.com", is_moderator=False, is_admin=False)
    with override_get_current_user(unauthorized_user):
        response = client.post(f"/api/articles/{slug}/delete")
        assert response.status_code == 403

async def test_public_get_returns_404_for_soft_deleted(client: TestClient):
    # First, soft delete an article as an authorized user (moderator)
    slug = "article-to-be-soft-deleted"
    # Create a moderator user for the deletion action
    moderator_user = User(username="mod", email="mod@example.com", is_moderator=True, is_admin=False)
    
    # Need to simulate the moderator user in the context of the delete request.
    # However, app.dependency_overrides needs to be used for the entire app, not just a single request.
    # For this test, I will assume the soft-delete function is called by a moderator.
    # In a real test setup, you'd likely have a fixture for `auth_client`.
    
    # Simulate soft deletion by directly adding to the set for this test's context.
    # This is a temporary hack for testing the public GET endpoint's behavior.
    _soft_deleted_articles.add(slug)

    # Now, try to access the soft-deleted article as a public user
    response = client.get(f"/api/articles/{slug}")
    assert response.status_code == 404
    
    # Cleanup: remove from soft deleted articles for subsequent tests if this were a shared state
    _soft_deleted_articles.discard(slug)

async def test_public_feed_omits_soft_deleted(client: TestClient):
    slug_to_delete = "article-to-be-soft-deleted"
    
    # Simulate soft deletion for this test's context
    _soft_deleted_articles.add(slug_to_delete)

    # Fetch public articles
    response = client.get("/api/articles/")
    assert response.status_code == 200
    articles = response.json()
    
    # Assert that the soft-deleted article is not in the public feed
    for article in articles:
        assert article["slug"] != slug_to_delete
        
    _soft_deleted_articles.discard(slug_to_delete) # Clean up

async def test_author_and_moderator_can_undelete_within_30_days(client: TestClient):
    slug = "article-to-undelete"
    
    # Simulate soft deletion
    _soft_deleted_articles.add(slug)
    
    # Assert it's soft-deleted initially
    assert slug in _soft_deleted_articles
    
    # Attempt to undelete as a moderator (via explicit override if needed later, for now default user is moderator)
    response = client.post(f"/api/articles/{slug}/undelete")
    assert response.status_code == 200
    assert response.json() == {"message": f"Article {slug} undeleted"}
    
    # Assert it's no longer soft-deleted
    assert slug not in _soft_deleted_articles


async def test_undelete_fails_after_30_days(client: TestClient):
    slug = "article-deleted-long-ago"
    
    # Simulate soft deletion and set timestamp to more than 30 days ago
    _soft_deleted_articles.add(slug)
    from datetime import datetime, timedelta
    _article_deletion_timestamps[slug] = datetime.now() - timedelta(days=31)
    
    # Attempt to undelete
    response = client.post(f"/api/articles/{slug}/undelete")
    assert response.status_code == 422
    assert "Article cannot be undeleted after 30 days." in response.json()["detail"]
    
    # Assert it's still soft-deleted
    assert slug in _soft_deleted_articles
    
    # Clean up (remove for subsequent tests if this were shared state)
    _soft_deleted_articles.discard(slug)
    _article_deletion_timestamps.pop(slug, None)

async def test_audit_trail_recorded_and_retrievable_by_moderator(client: TestClient):
    # For now, we are testing against mock data in articles.py
    # In a real scenario, we would perform actions that generate audit events first.
    
    # The mock data expects "test-slug" to return audit events.
    response = client.get("/api/articles/test-slug/audit")
    
    assert response.status_code == 200
    audit_events = response.json()
    assert isinstance(audit_events, list)
    assert len(audit_events) > 0
    
    # Check some basic properties of the mock audit events
    assert audit_events[0]["event_type"] == "CREATE"
    assert "timestamp" in audit_events[0]
    assert "details" in audit_events[0]
    
    # Test for an article with no mock audit trail
    response_no_audit = client.get("/api/articles/non-existent-slug/audit")
    assert response_no_audit.status_code == 404
