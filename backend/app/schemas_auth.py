from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from typing import Literal
from app.schemas import OrganizationCreate


class CaptchaSecurity(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    captcha_token: str | None = Field(default=None, max_length=4096)


class AuthEmail(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: EmailStr = Field(max_length=254)
    gotrue_meta_security: CaptchaSecurity = Field(default_factory=CaptchaSecurity)


class AuthLogin(AuthEmail):
    password: str = Field(min_length=1, max_length=1024, repr=False)


class AuthMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=2, max_length=150)
    role: Literal["volunteer", "organizer"] = "volunteer"
    organization_registration_draft: OrganizationCreate | None = None


class AuthRecovery(AuthEmail):
    code_challenge: str = Field(
        min_length=43, max_length=128, pattern="^[A-Za-z0-9_-]+$"
    )
    code_challenge_method: Literal["s256"]


class AuthRegister(AuthLogin):
    password: str = Field(min_length=8, max_length=72, repr=False)
    data: AuthMetadata
    code_challenge: str = Field(
        min_length=43, max_length=128, pattern="^[A-Za-z0-9_-]+$"
    )
    code_challenge_method: Literal["s256"]

    @field_validator("password")
    @classmethod
    def password_byte_limit(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Mật khẩu vượt giới hạn 72 byte.")
        return value
