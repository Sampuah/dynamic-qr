from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


class UserRegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255, pattern=EMAIL_PATTERN)
    password: str = Field(min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255, pattern=EMAIL_PATTERN)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: int
    email: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QRCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    target_url: HttpUrl

    @field_validator("target_url")
    @classmethod
    def validate_url_length(cls, value: HttpUrl) -> HttpUrl:
        if len(str(value)) > 2048:
            msg = "Target URL exceeds maximum length of 2048 characters."
            raise ValueError(msg)
        return value


class QRUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=100)
    target_url: HttpUrl | None = None
    is_active: bool | None = None

    @field_validator("target_url")
    @classmethod
    def validate_url_length(cls, value: HttpUrl | None) -> HttpUrl | None:
        if value is not None and len(str(value)) > 2048:
            msg = "Target URL exceeds maximum length of 2048 characters."
            raise ValueError(msg)
        return value


class QRResponse(BaseModel):
    id: int
    title: str
    slug: str
    target_url: str
    is_active: bool
    scan_count: int = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
