from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import date


# ---------- USER MODELS ----------

class UserCreate(BaseModel):
    email: str
    password: str

    @field_validator("password")
    def limit_password_length(cls, v):
        return v[:72]  # bcrypt-safe length


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    message: str
    access_token: Optional[str] = None
    token_type: Optional[str] = "bearer"


# ---------- TRANSACTION MODELS ----------

class TransactionCreate(BaseModel):
    amount: float
    category: Optional[str] = None
    description: Optional[str] = None
    merchant: Optional[str] = None
    payment_method: Optional[str] = None
    transaction_date: Optional[date] = None


class TransactionResponse(TransactionCreate):
    id: int
    user_id: int

    class Config:
        from_attributes = True  # replaces orm_mode in Pydantic v2
