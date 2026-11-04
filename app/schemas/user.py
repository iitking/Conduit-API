from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserRegisterRequest(BaseModel):
    user: UserRegister


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserLoginRequest(BaseModel):
    user: UserLogin


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    username: str | None = Field(default=None, min_length=1, max_length=64)
    password: str | None = Field(default=None, min_length=6, max_length=128)
    bio: str | None = None
    image: str | None = None


class UserUpdateRequest(BaseModel):
    user: UserUpdate


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    email: EmailStr
    token: str
    username: str
    bio: str | None = None
    image: str | None = None


class UserResponse(BaseModel):
    user: UserOut
