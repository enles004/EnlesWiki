from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class LinkGithubAccountRequest(BaseModel):
    github_token: str = Field(..., description="GitHub personal access token")


class UserGithubResponse(BaseModel):
    id: str
    user_id: str
    github_username: str
    github_email: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


__all__ = ["LinkGithubAccountRequest", "UserGithubResponse"]
