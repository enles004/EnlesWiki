from pydantic import BaseModel
from typing import Optional, Generic, TypeVar

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    message: str
    status: int
    data: Optional[T] = None


class ApiResponseWithMetadata(BaseModel, Generic[T]):
    message: str
    status: int
    data: Optional[T] = None
    metadata: Optional[dict] = None


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
