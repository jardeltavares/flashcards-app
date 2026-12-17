from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from app.models.models import RoleEnum, CardType


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserBase(BaseModel):
    email: EmailStr
    name: str


class UserCreate(UserBase):
    password: str = Field(min_length=8)


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    is_active: Optional[bool] = None
    is_blocked: Optional[bool] = None
    role: Optional[RoleEnum] = None


class PasswordChange(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=8)


class UserOut(BaseModel):
    id: int
    email: EmailStr
    name: str
    role: RoleEnum
    is_active: bool
    is_blocked: bool
    created_at: datetime
    last_login_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class DeckBase(BaseModel):
    name: str
    description: str = ""
    category: str = "Geral"
    color: str = "#4F46E5"
    icon: str = "book"


class DeckCreate(DeckBase):
    pass


class DeckUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    archived: Optional[bool] = None


class DeckOut(DeckBase):
    id: int
    owner_id: int
    archived: bool
    created_at: datetime
    updated_at: datetime
    card_count: int = 0
    due_count: int = 0
    new_count: int = 0
    model_config = ConfigDict(from_attributes=True)


class CardBase(BaseModel):
    type: CardType = CardType.basic
    front: str
    back: str
    notes: str = ""
    image_url: Optional[str] = None
    choices: Optional[List[str]] = None
    correct_answer: Optional[str] = None
    tags: List[str] = []


class CardCreate(CardBase):
    pass


class CardUpdate(BaseModel):
    type: Optional[CardType] = None
    front: Optional[str] = None
    back: Optional[str] = None
    notes: Optional[str] = None
    image_url: Optional[str] = None
    choices: Optional[List[str]] = None
    correct_answer: Optional[str] = None
    tags: Optional[List[str]] = None
    suspended: Optional[bool] = None


class CardOut(BaseModel):
    id: int
    deck_id: int
    owner_id: int
    type: CardType
    front: str
    back: str
    notes: str
    image_url: Optional[str]
    choices: Optional[List[str]] = None
    correct_answer: Optional[str] = None
    suspended: bool
    tags: List[str] = []
    created_at: datetime
    updated_at: datetime
    state: Optional[str] = None
    due_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class StudyAnswer(BaseModel):
    card_id: int
    rating: int = Field(ge=1, le=4)


class StudySessionStart(BaseModel):
    deck_id: Optional[int] = None


class ReviewOut(BaseModel):
    card_id: int
    rating: int
    next_due_at: datetime
    scheduled_days: int
    state: str
    stability: float
    difficulty: float


class DeckStats(BaseModel):
    deck_id: int
    total: int
    new: int
    learning: int
    review: int
    due: int


class DashboardOut(BaseModel):
    total_cards: int
    total_decks: int
    due_today: int
    overdue: int
    learned: int
    streak_days: int
    total_study_time_minutes: int
    reviews_today: int
    new_today: int


class AdminStats(BaseModel):
    total_users: int
    active_users: int
    new_users_7d: int
    total_decks: int
    total_cards: int
    total_reviews: int
    reviews_7d: int


class ActivityOut(BaseModel):
    id: int
    user_id: Optional[int]
    action: str
    details: str
    ip_address: Optional[str]
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class UserSettingsOut(BaseModel):
    daily_new_limit: int
    daily_review_limit: int
    theme: str
    model_config = ConfigDict(from_attributes=True)


class UserSettingsUpdate(BaseModel):
    daily_new_limit: Optional[int] = Field(default=None, ge=0, le=500)
    daily_review_limit: Optional[int] = Field(default=None, ge=0, le=2000)
    theme: Optional[str] = None
