from pydantic import BaseModel
from typing import List, Optional

class AuditEvent(BaseModel):
    event_type: str
    timestamp: str
    details: dict

class User(BaseModel):
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    disabled: Optional[bool] = None
    is_moderator: bool = False
    is_admin: bool = False

class UserInDB(User):
    hashed_password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
