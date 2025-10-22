from fastapi import FastAPI, APIRouter, Depends, HTTPException, status
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List, Optional
from datetime import datetime
from bson import ObjectId
import socketio

from models import (
    UserCreate, UserLogin, UserUpdate, UserResponse, UserLocation,
    MissionCreate, MissionUpdate, MissionResponse,
    MessageCreate, MessageResponse,
    AuthResponse, MissionStatus, UserType
)
from auth import (
    get_password_hash, verify_password, create_access_token,
    get_current_user
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'anam_db')]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Socket.IO setup
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins='*',
    logger=True,
    engineio_logger=True
)
socket_app = socketio.ASGIApp(sio, app)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Helper function to convert ObjectId to string
def serialize_doc(doc):
    if doc and "_id" in doc:
        doc["id"] = str(doc["_id"])
        del doc["_id"]
    return doc

# ============= AUTH ENDPOINTS =============

@api_router.post("/auth/register", response_model=AuthResponse)
async def register(user: UserCreate):
    """Register a new user"""
    # Check if user exists
    existing_user = await db.users.find_one({"email": user.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    user_dict = user.dict()
    user_dict["password_hash"] = get_password_hash(user_dict.pop("password"))
    user_dict["is_available"] = False
    user_dict["rating"] = 0.0
    user_dict["completed_missions"] = 0
    user_dict["created_at"] = datetime.utcnow()
    user_dict["location"] = None
    
    result = await db.users.insert_one(user_dict)
    user_dict["id"] = str(result.inserted_id)
    
    # Create access token
    access_token = create_access_token(data={"sub": user_dict["id"]})
    
    # Remove password hash from response
    del user_dict["password_hash"]
    del user_dict["_id"]
    
    return AuthResponse(
        access_token=access_token,
        user=UserResponse(**user_dict)
    )

@api_router.post("/auth/login", response_model=AuthResponse)
async def login(credentials: UserLogin):
    """Login user"""
    user = await db.users.find_one({"email": credentials.email})
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password"
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": str(user["_id"])})
    
    # Prepare user response
    user = serialize_doc(user)
    del user["password_hash"]
    
    return AuthResponse(
        access_token=access_token,
        user=UserResponse(**user)
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current user info"""
    user = await db.users.find_one({"_id": ObjectId(current_user["user_id"])})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user = serialize_doc(user)
    del user["password_hash"]
    return UserResponse(**user)

@api_router.put("/auth/me", response_model=UserResponse)
async def update_me(
    update_data: UserUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update current user info"""
    update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
    
    if update_dict:
        await db.users.update_one(
            {"_id": ObjectId(current_user["user_id"])},
            {"$set": update_dict}
        )
    
    user = await db.users.find_one({"_id": ObjectId(current_user["user_id"])})
    user = serialize_doc(user)
    del user["password_hash"]
    return UserResponse(**user)

@api_router.post("/users/location")
async def update_location(
    location: UserLocation,
    current_user: dict = Depends(get_current_user)
):
    """Update user location"""
    await db.users.update_one(
        {"_id": ObjectId(current_user["user_id"])},
        {"$set": {
            "location": {
                "lat": location.lat,
                "lng": location.lng
            }
        }}
    )
    return {"message": "Location updated"}

@api_router.get("/users/helpers", response_model=List[UserResponse])
async def get_available_helpers(
    lat: Optional[float] = None,
    lng: Optional[float] = None,
    max_distance: float = 10.0
):
    """Get available helpers nearby"""
    query = {
        "is_available": True,
        "$or": [
            {"user_type": UserType.HELPER},
            {"user_type": UserType.BOTH}
        ]
    }
    
    helpers = await db.users.find(query).to_list(100)
    helpers = [serialize_doc(h) for h in helpers]
    
    # Remove password hash
    for helper in helpers:
        del helper["password_hash"]
    
    return [UserResponse(**h) for h in helpers]

# ============= MISSION ENDPOINTS =============

@api_router.post("/missions", response_model=MissionResponse)
async def create_mission(
    mission: MissionCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new mission"""
    user = await db.users.find_one({"_id": ObjectId(current_user["user_id"])})
    
    mission_dict = mission.dict()
    mission_dict["seeker_id"] = current_user["user_id"]
    mission_dict["seeker_name"] = user["name"]
    mission_dict["helper_id"] = None
    mission_dict["helper_name"] = None
    mission_dict["status"] = MissionStatus.PENDING
    mission_dict["created_at"] = datetime.utcnow()
    mission_dict["accepted_at"] = None
    mission_dict["completed_at"] = None
    
    result = await db.missions.insert_one(mission_dict)
    mission_dict["id"] = str(result.inserted_id)
    del mission_dict["_id"]
    
    # Notify all connected helpers via Socket.IO
    await sio.emit('new_mission', mission_dict)
    
    return MissionResponse(**mission_dict)

@api_router.get("/missions", response_model=List[MissionResponse])
async def get_missions(
    status_filter: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get missions (pending for helpers, all for seekers)"""
    user = await db.users.find_one({"_id": ObjectId(current_user["user_id"])})
    
    query = {}
    if status_filter:
        query["status"] = status_filter
    else:
        # Show pending missions for helpers, all missions for user's missions
        query = {
            "$or": [
                {"status": MissionStatus.PENDING},
                {"seeker_id": current_user["user_id"]},
                {"helper_id": current_user["user_id"]}
            ]
        }
    
    missions = await db.missions.find(query).sort("created_at", -1).to_list(100)
    missions = [serialize_doc(m) for m in missions]
    
    return [MissionResponse(**m) for m in missions]

@api_router.get("/missions/my", response_model=List[MissionResponse])
async def get_my_missions(current_user: dict = Depends(get_current_user)):
    """Get user's missions (as seeker or helper)"""
    missions = await db.missions.find({
        "$or": [
            {"seeker_id": current_user["user_id"]},
            {"helper_id": current_user["user_id"]}
        ]
    }).sort("created_at", -1).to_list(100)
    
    missions = [serialize_doc(m) for m in missions]
    return [MissionResponse(**m) for m in missions]

@api_router.get("/missions/{mission_id}", response_model=MissionResponse)
async def get_mission(mission_id: str):
    """Get mission details"""
    mission = await db.missions.find_one({"_id": ObjectId(mission_id)})
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    
    mission = serialize_doc(mission)
    return MissionResponse(**mission)

@api_router.put("/missions/{mission_id}/accept")
async def accept_mission(
    mission_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Accept a mission"""
    mission = await db.missions.find_one({"_id": ObjectId(mission_id)})
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    
    if mission["status"] != MissionStatus.PENDING:
        raise HTTPException(status_code=400, detail="Mission already accepted")
    
    user = await db.users.find_one({"_id": ObjectId(current_user["user_id"])})
    
    await db.missions.update_one(
        {"_id": ObjectId(mission_id)},
        {"$set": {
            "helper_id": current_user["user_id"],
            "helper_name": user["name"],
            "status": MissionStatus.ACCEPTED,
            "accepted_at": datetime.utcnow()
        }}
    )
    
    # Notify seeker via Socket.IO
    await sio.emit('mission_accepted', {
        "mission_id": mission_id,
        "helper_id": current_user["user_id"],
        "helper_name": user["name"]
    }, room=mission["seeker_id"])
    
    return {"message": "Mission accepted"}

@api_router.put("/missions/{mission_id}/status")
async def update_mission_status(
    mission_id: str,
    update: MissionUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update mission status"""
    mission = await db.missions.find_one({"_id": ObjectId(mission_id)})
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")
    
    update_dict = {}
    if update.status:
        update_dict["status"] = update.status
        if update.status == MissionStatus.COMPLETED:
            update_dict["completed_at"] = datetime.utcnow()
    
    await db.missions.update_one(
        {"_id": ObjectId(mission_id)},
        {"$set": update_dict}
    )
    
    return {"message": "Mission updated"}

# ============= MESSAGE ENDPOINTS =============

@api_router.post("/messages", response_model=MessageResponse)
async def send_message(
    message: MessageCreate,
    current_user: dict = Depends(get_current_user)
):
    """Send a message"""
    user = await db.users.find_one({"_id": ObjectId(current_user["user_id"])})
    
    message_dict = message.dict()
    message_dict["sender_id"] = current_user["user_id"]
    message_dict["sender_name"] = user["name"]
    message_dict["timestamp"] = datetime.utcnow()
    
    result = await db.messages.insert_one(message_dict)
    message_dict["id"] = str(result.inserted_id)
    del message_dict["_id"]
    
    # Send via Socket.IO
    await sio.emit('new_message', message_dict, room=message.receiver_id)
    
    return MessageResponse(**message_dict)

@api_router.get("/messages/{mission_id}", response_model=List[MessageResponse])
async def get_messages(mission_id: str):
    """Get messages for a mission"""
    messages = await db.messages.find(
        {"mission_id": mission_id}
    ).sort("timestamp", 1).to_list(1000)
    
    messages = [serialize_doc(m) for m in messages]
    return [MessageResponse(**m) for m in messages]

# ============= SOCKET.IO EVENTS =============

@sio.event
async def connect(sid, environ):
    logger.info(f"Client connected: {sid}")

@sio.event
async def disconnect(sid):
    logger.info(f"Client disconnected: {sid}")

@sio.event
async def join_room(sid, data):
    """Join a room (typically user's own room for notifications)"""
    room = data.get('room')
    if room:
        sio.enter_room(sid, room)
        logger.info(f"Client {sid} joined room {room}")

@sio.event
async def send_message(sid, data):
    """Handle real-time message sending"""
    message_dict = data
    message_dict["timestamp"] = datetime.utcnow()
    
    # Save to database
    result = await db.messages.insert_one(message_dict)
    message_dict["id"] = str(result.inserted_id)
    
    # Emit to receiver
    await sio.emit('new_message', message_dict, room=data['receiver_id'])

# ============= ROOT ENDPOINT =============

@api_router.get("/")
async def root():
    return {"message": "ANAM API - Connecting helpers and seekers"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
