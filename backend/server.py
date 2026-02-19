from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import secrets
import httpx

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', secrets.token_hex(32))
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# Create the main app
app = FastAPI(title="Dossiers Nébrya API")

# Create router with /api prefix
api_router = APIRouter(prefix="/api")

security = HTTPBearer()

# ============ MODELS ============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    created_at: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class EpisodeCreate(BaseModel):
    title: str
    description: str
    category: str
    tone: str
    duration: str = "12-15 min"
    format: str = "Long"

class EpisodeUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    tone: Optional[str] = None
    duration: Optional[str] = None
    format: Optional[str] = None
    status: Optional[str] = None
    youtube_url: Optional[str] = None

class EpisodeResponse(BaseModel):
    id: str
    title: str
    description: str
    category: str
    tone: str
    duration: str
    format: str
    status: str
    youtube_url: Optional[str]
    created_at: str
    updated_at: str

class SettingsUpdate(BaseModel):
    webhook_url: Optional[str] = None
    webhook_secret: Optional[str] = None
    test_mode: Optional[bool] = None

class SettingsResponse(BaseModel):
    id: str
    webhook_url: str
    webhook_secret: str
    test_mode: bool
    updated_at: str

class ProductionUpdatePayload(BaseModel):
    episode_id: str
    status: str
    youtube_url: Optional[str] = None

class ActivityLogResponse(BaseModel):
    id: str
    action: str
    entity_type: str
    entity_id: str
    entity_title: str
    user_id: str
    user_name: str
    created_at: str

class WebhookPayload(BaseModel):
    title: str
    description: str
    category: str
    tone: str
    duration: str
    format: str
    episode_id: str

# ============ HELPERS ============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_token(user_id: str, email: str, role: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=401, detail="Utilisateur non trouvé")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expiré")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token invalide")

async def log_activity(action: str, entity_type: str, entity_id: str, entity_title: str, user_id: str, user_name: str):
    log_doc = {
        "id": str(uuid.uuid4()),
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "entity_title": entity_title,
        "user_id": user_id,
        "user_name": user_name,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.activity_logs.insert_one(log_doc)

# ============ AUTH ROUTES ============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Cet email est déjà utilisé")
    
    user_id = str(uuid.uuid4())
    user_doc = {
        "id": user_id,
        "email": user_data.email,
        "password": hash_password(user_data.password),
        "name": user_data.name,
        "role": "admin",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user_doc)
    
    token = create_token(user_id, user_data.email, "admin")
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse(
            id=user_id,
            email=user_data.email,
            name=user_data.name,
            role="admin",
            created_at=user_doc["created_at"]
        )
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if not user or not verify_password(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect")
    
    token = create_token(user["id"], user["email"], user["role"])
    
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            role=user["role"],
            created_at=user["created_at"]
        )
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        name=current_user["name"],
        role=current_user["role"],
        created_at=current_user["created_at"]
    )

# ============ EPISODE ROUTES ============

@api_router.get("/episodes", response_model=List[EpisodeResponse])
async def get_episodes(current_user: dict = Depends(get_current_user)):
    episodes = await db.episodes.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return [EpisodeResponse(**ep) for ep in episodes]

@api_router.get("/episodes/{episode_id}", response_model=EpisodeResponse)
async def get_episode(episode_id: str, current_user: dict = Depends(get_current_user)):
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    return EpisodeResponse(**episode)

@api_router.post("/episodes", response_model=EpisodeResponse)
async def create_episode(episode_data: EpisodeCreate, current_user: dict = Depends(get_current_user)):
    episode_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    episode_doc = {
        "id": episode_id,
        "title": episode_data.title,
        "description": episode_data.description,
        "category": episode_data.category,
        "tone": episode_data.tone,
        "duration": episode_data.duration,
        "format": episode_data.format,
        "status": "draft",
        "youtube_url": None,
        "created_at": now,
        "updated_at": now
    }
    await db.episodes.insert_one(episode_doc)
    
    await log_activity(
        action="created",
        entity_type="episode",
        entity_id=episode_id,
        entity_title=episode_data.title,
        user_id=current_user["id"],
        user_name=current_user["name"]
    )
    
    return EpisodeResponse(**episode_doc)

@api_router.put("/episodes/{episode_id}", response_model=EpisodeResponse)
async def update_episode(episode_id: str, episode_data: EpisodeUpdate, current_user: dict = Depends(get_current_user)):
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    update_data = {k: v for k, v in episode_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.episodes.update_one({"id": episode_id}, {"$set": update_data})
    
    updated_episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    
    await log_activity(
        action="updated",
        entity_type="episode",
        entity_id=episode_id,
        entity_title=updated_episode["title"],
        user_id=current_user["id"],
        user_name=current_user["name"]
    )
    
    return EpisodeResponse(**updated_episode)

@api_router.delete("/episodes/{episode_id}")
async def delete_episode(episode_id: str, current_user: dict = Depends(get_current_user)):
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    await db.episodes.delete_one({"id": episode_id})
    
    await log_activity(
        action="deleted",
        entity_type="episode",
        entity_id=episode_id,
        entity_title=episode["title"],
        user_id=current_user["id"],
        user_name=current_user["name"]
    )
    
    return {"message": "Épisode supprimé"}

# ============ WEBHOOK HELPER ============

async def send_webhook(webhook_url: str, webhook_secret: str, payload: dict, episode_id: str, episode_title: str, user_id: str, user_name: str) -> bool:
    """Send HTTP POST to webhook URL. Returns True on success, False on failure."""
    headers = {
        "Content-Type": "application/json"
    }
    if webhook_secret:
        headers["X-Webhook-Secret"] = webhook_secret
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(webhook_url, json=payload, headers=headers)
            response.raise_for_status()
            logger.info(f"Webhook sent successfully to {webhook_url} for episode {episode_id}")
            return True
    except httpx.TimeoutException as e:
        logger.error(f"Webhook timeout for episode {episode_id}: {str(e)}")
        await log_activity(
            action="webhook_error",
            entity_type="episode",
            entity_id=episode_id,
            entity_title=f"{episode_title} - Timeout",
            user_id=user_id,
            user_name=user_name
        )
        return False
    except httpx.HTTPStatusError as e:
        logger.error(f"Webhook HTTP error for episode {episode_id}: {e.response.status_code} - {e.response.text}")
        await log_activity(
            action="webhook_error",
            entity_type="episode",
            entity_id=episode_id,
            entity_title=f"{episode_title} - HTTP {e.response.status_code}",
            user_id=user_id,
            user_name=user_name
        )
        return False
    except Exception as e:
        logger.error(f"Webhook error for episode {episode_id}: {str(e)}")
        await log_activity(
            action="webhook_error",
            entity_type="episode",
            entity_id=episode_id,
            entity_title=f"{episode_title} - {str(e)[:50]}",
            user_id=user_id,
            user_name=user_name
        )
        return False

# ============ WEBHOOK TRIGGER ROUTES ============

@api_router.post("/episodes/{episode_id}/generate-script")
async def generate_script(episode_id: str, current_user: dict = Depends(get_current_user)):
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    settings = await db.settings.find_one({}, {"_id": 0})
    if not settings or not settings.get("webhook_url"):
        raise HTTPException(status_code=400, detail="URL du webhook non configurée")
    
    webhook_url = settings["webhook_url"]
    webhook_secret = settings.get("webhook_secret", "")
    
    # Build webhook payload
    payload = {
        "episode_id": episode_id,
        "action": "generate_script",
        "title": episode["title"],
        "description": episode["description"],
        "category": episode["category"],
        "tone": episode["tone"],
        "duration": episode["duration"],
        "format": episode["format"]
    }
    
    # Send webhook request
    success = await send_webhook(
        webhook_url=webhook_url,
        webhook_secret=webhook_secret,
        payload=payload,
        episode_id=episode_id,
        episode_title=episode["title"],
        user_id=current_user["id"],
        user_name=current_user["name"]
    )
    
    if success:
        # Update status to script_ready
        await db.episodes.update_one(
            {"id": episode_id},
            {"$set": {"status": "script_ready", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        await log_activity(
            action="script_generated",
            entity_type="episode",
            entity_id=episode_id,
            entity_title=episode["title"],
            user_id=current_user["id"],
            user_name=current_user["name"]
        )
        
        return {"message": "Génération du script lancée", "success": True}
    else:
        # Update status to failed
        await db.episodes.update_one(
            {"id": episode_id},
            {"$set": {"status": "failed", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        raise HTTPException(status_code=502, detail="Échec de l'envoi au webhook n8n")

@api_router.post("/episodes/{episode_id}/launch-production")
async def launch_production(episode_id: str, current_user: dict = Depends(get_current_user)):
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    settings = await db.settings.find_one({}, {"_id": 0})
    if not settings or not settings.get("webhook_url"):
        raise HTTPException(status_code=400, detail="URL du webhook non configurée")
    
    webhook_url = settings["webhook_url"]
    webhook_secret = settings.get("webhook_secret", "")
    
    # Build webhook payload
    payload = {
        "episode_id": episode_id,
        "action": "launch_production",
        "title": episode["title"],
        "description": episode["description"],
        "category": episode["category"],
        "tone": episode["tone"],
        "duration": episode["duration"],
        "format": episode["format"]
    }
    
    # Send webhook request
    success = await send_webhook(
        webhook_url=webhook_url,
        webhook_secret=webhook_secret,
        payload=payload,
        episode_id=episode_id,
        episode_title=episode["title"],
        user_id=current_user["id"],
        user_name=current_user["name"]
    )
    
    if success:
        # Update status to producing
        await db.episodes.update_one(
            {"id": episode_id},
            {"$set": {"status": "producing", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        await log_activity(
            action="production_launched",
            entity_type="episode",
            entity_id=episode_id,
            entity_title=episode["title"],
            user_id=current_user["id"],
            user_name=current_user["name"]
        )
        
        return {"message": "Production lancée", "success": True}
    else:
        # Update status to failed
        await db.episodes.update_one(
            {"id": episode_id},
            {"$set": {"status": "failed", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        raise HTTPException(status_code=502, detail="Échec de l'envoi au webhook n8n")

# ============ PRODUCTION UPDATE (n8n callback) ============

@api_router.post("/production-update")
async def production_update(
    payload: ProductionUpdatePayload,
    x_webhook_secret: Optional[str] = Header(None)
):
    settings = await db.settings.find_one({}, {"_id": 0})
    
    if settings and settings.get("webhook_secret"):
        if x_webhook_secret != settings["webhook_secret"]:
            raise HTTPException(status_code=403, detail="Secret webhook invalide")
    
    episode = await db.episodes.find_one({"id": payload.episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    valid_statuses = ["draft", "script_ready", "producing", "completed", "uploaded", "failed"]
    if payload.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Statut invalide. Valeurs acceptées: {valid_statuses}")
    
    update_data = {
        "status": payload.status,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    if payload.youtube_url:
        update_data["youtube_url"] = payload.youtube_url
    
    await db.episodes.update_one({"id": payload.episode_id}, {"$set": update_data})
    
    await log_activity(
        action=f"status_changed_to_{payload.status}",
        entity_type="episode",
        entity_id=payload.episode_id,
        entity_title=episode["title"],
        user_id="system",
        user_name="n8n Webhook"
    )
    
    return {"message": "Statut mis à jour", "episode_id": payload.episode_id, "status": payload.status}

# ============ SETTINGS ROUTES ============

@api_router.get("/settings", response_model=SettingsResponse)
async def get_settings(current_user: dict = Depends(get_current_user)):
    settings = await db.settings.find_one({}, {"_id": 0})
    
    if not settings:
        # Create default settings
        settings = {
            "id": str(uuid.uuid4()),
            "webhook_url": "",
            "webhook_secret": "",
            "test_mode": True,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.settings.insert_one(settings)
    
    return SettingsResponse(**settings)

@api_router.put("/settings", response_model=SettingsResponse)
async def update_settings(settings_data: SettingsUpdate, current_user: dict = Depends(get_current_user)):
    settings = await db.settings.find_one({}, {"_id": 0})
    
    if not settings:
        settings = {
            "id": str(uuid.uuid4()),
            "webhook_url": "",
            "webhook_secret": "",
            "test_mode": True,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.settings.insert_one(settings)
    
    update_data = {k: v for k, v in settings_data.model_dump().items() if v is not None}
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.settings.update_one({}, {"$set": update_data})
    
    updated_settings = await db.settings.find_one({}, {"_id": 0})
    
    await log_activity(
        action="settings_updated",
        entity_type="settings",
        entity_id=settings["id"],
        entity_title="Configuration",
        user_id=current_user["id"],
        user_name=current_user["name"]
    )
    
    return SettingsResponse(**updated_settings)

# ============ ACTIVITY LOGS ============

@api_router.get("/activity-logs", response_model=List[ActivityLogResponse])
async def get_activity_logs(limit: int = 20, current_user: dict = Depends(get_current_user)):
    logs = await db.activity_logs.find({}, {"_id": 0}).sort("created_at", -1).to_list(limit)
    return [ActivityLogResponse(**log) for log in logs]

# ============ STATS ============

@api_router.get("/stats")
async def get_stats(current_user: dict = Depends(get_current_user)):
    total = await db.episodes.count_documents({})
    draft = await db.episodes.count_documents({"status": "draft"})
    script_ready = await db.episodes.count_documents({"status": "script_ready"})
    producing = await db.episodes.count_documents({"status": "producing"})
    completed = await db.episodes.count_documents({"status": "completed"})
    uploaded = await db.episodes.count_documents({"status": "uploaded"})
    failed = await db.episodes.count_documents({"status": "failed"})
    
    return {
        "total": total,
        "draft": draft,
        "script_ready": script_ready,
        "producing": producing,
        "completed": completed,
        "uploaded": uploaded,
        "failed": failed,
        "in_production": producing + script_ready
    }

# ============ ROOT ============

@api_router.get("/")
async def root():
    return {"message": "Dossiers Nébrya API", "version": "1.0.0"}

# Include router
app.include_router(api_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
