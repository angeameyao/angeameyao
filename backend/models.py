from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserType(str, Enum):
    SEEKER = "seeker"
    HELPER = "helper"
    BOTH = "both"

class MissionUrgency(str, Enum):
    URGENT = "urgent"
    EXPRESS = "express"
    STANDARD = "standard"

class MissionStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class Location(BaseModel):
    lat: float
    lng: float
    address: Optional[str] = None

# User Models
class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    phone: str
    user_type: UserType = UserType.BOTH

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    user_type: Optional[UserType] = None
    profile_photo: Optional[str] = None
    is_available: Optional[bool] = None

class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    user_type: UserType
    is_available: bool = False
    rating: float = 0.0
    completed_missions: int = 0
    profile_photo: Optional[str] = None
    location: Optional[Location] = None
    created_at: datetime

class UserLocation(BaseModel):
    lat: float
    lng: float

# Mission Models
class MissionCreate(BaseModel):
    title: str
    description: str
    category: str
    urgency: MissionUrgency
    location: Location
    price_offered: float

class MissionUpdate(BaseModel):
    status: Optional[MissionStatus] = None
    helper_id: Optional[str] = None

class MissionResponse(BaseModel):
    id: str
    seeker_id: str
    seeker_name: str
    helper_id: Optional[str] = None
    helper_name: Optional[str] = None
    title: str
    description: str
    category: str
    urgency: MissionUrgency
    location: Location
    status: MissionStatus
    price_offered: float
    created_at: datetime
    accepted_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

# Message Models
class MessageCreate(BaseModel):
    mission_id: str
    receiver_id: str
    message: str

class MessageResponse(BaseModel):
    id: str
    mission_id: str
    sender_id: str
    sender_name: str
    receiver_id: str
    message: str
    timestamp: datetime

# Auth Response
class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
