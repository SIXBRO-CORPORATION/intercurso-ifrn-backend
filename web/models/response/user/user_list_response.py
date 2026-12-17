from typing import List

from pydantic import BaseModel, Field

from web.models.response.user.user_response import UserResponse


class UserListResponse(BaseModel):
    items: List[UserResponse] = Field()
    total: int = Field()
    page: int = Field()
    size: int = Field()
