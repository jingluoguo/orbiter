from typing import Generic, TypeVar

from pydantic import BaseModel, Field


T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int = Field(default=0)
    msg: str = Field(default="success")
    data: T | None = Field(default=None)

    @classmethod
    def success(cls, data: T | None = None, msg: str = "success") -> "ApiResponse[T]":
        return cls(code=0, msg=msg, data=data)
