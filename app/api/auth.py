from fastapi import Depends, HTTPException, status
from typing import Annotated

from app.api.models import User

# Placeholder for a more robust authentication system
# In a real application, this would involve JWT decoding and user lookup

async def get_current_user():
    # This is a mock function for now. In a real app, it would validate a token
    # and return the user. For testing purposes, we'll return a fixed user.
    return User(username="testmoderator", email="moderator@example.com", is_moderator=True, is_admin=False)

async def get_current_moderator_user(current_user: Annotated[User, Depends(get_current_user)]):
    if not current_user.is_moderator and not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions",
        )
    return current_user
