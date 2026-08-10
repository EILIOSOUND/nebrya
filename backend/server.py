from fastapi import FastAPI, APIRouter, HTTPException, Depends, Header, Request, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import FileResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import asyncio
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Dict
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

# Store active production jobs in memory (in production, use Redis)
active_productions: Dict[str, dict] = {}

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
    voice_id: Optional[str] = None
    voice_name: Optional[str] = None
    price_gpt_per_1k_tokens: Optional[float] = None
    price_elevenlabs_per_1k_chars: Optional[float] = None
    price_dalle_per_image: Optional[float] = None

class SettingsResponse(BaseModel):
    id: str
    webhook_url: str
    webhook_secret: str
    test_mode: bool
    voice_id: Optional[str] = None
    voice_name: Optional[str] = None
    price_gpt_per_1k_tokens: float = 0.005
    price_elevenlabs_per_1k_chars: float = 0.18
    price_dalle_per_image: float = 0.04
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
async def generate_script(episode_id: str, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    settings = await db.settings.find_one({}, {"_id": 0})
    
    # CHECK TEST MODE - bypass webhook if enabled
    if settings and settings.get("test_mode", True):
        # Run internal pipeline instead of webhook
        logger.info(f"Test mode enabled - running internal script generation for {episode_id}")
        
        # Update status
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
        
        return {"message": "Script généré (mode test)", "success": True, "test_mode": True}
    
    # PRODUCTION MODE - send to webhook
    if not settings or not settings.get("webhook_url"):
        raise HTTPException(status_code=400, detail="URL du webhook non configurée")
    
    webhook_url = settings["webhook_url"]
    webhook_secret = settings.get("webhook_secret", "")
    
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
        await db.episodes.update_one(
            {"id": episode_id},
            {"$set": {"status": "failed", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        raise HTTPException(status_code=502, detail="Échec de l'envoi au webhook n8n")

@api_router.post("/episodes/{episode_id}/launch-production")
async def launch_production(episode_id: str, background_tasks: BackgroundTasks, current_user: dict = Depends(get_current_user)):
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    settings = await db.settings.find_one({}, {"_id": 0})
    
    # CHECK TEST MODE - run internal pipeline instead of webhook
    if settings and settings.get("test_mode", True):
        logger.info(f"Test mode enabled - running internal production pipeline for {episode_id}")
        
        # Check if production is already running
        if episode_id in active_productions:
            job = active_productions[episode_id]
            if job.get("status") == "running":
                return {"message": "Production déjà en cours", "job": job, "test_mode": True}
        
        # Store job reference
        active_productions[episode_id] = {
            "status": "running",
            "progress": 0,
            "current_step": "Initialisation...",
            "error": None
        }
        
        # Update episode status
        await db.episodes.update_one(
            {"id": episode_id},
            {"$set": {"status": "producing", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        
        await log_activity(
            action="full_production_started",
            entity_type="episode",
            entity_id=episode_id,
            entity_title=episode["title"],
            user_id=current_user["id"],
            user_name=current_user["name"]
        )
        
        # Start internal production pipeline in background
        background_tasks.add_task(run_full_production, episode, current_user)
        
        return {"message": "Production interne lancée (mode test)", "success": True, "test_mode": True}
    
    # PRODUCTION MODE - send to n8n webhook
    if not settings or not settings.get("webhook_url"):
        raise HTTPException(status_code=400, detail="URL du webhook non configurée (désactivez le mode test ou configurez l'URL)")
    
    webhook_url = settings["webhook_url"]
    webhook_secret = settings.get("webhook_secret", "")
    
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
        
        return {"message": "Production lancée via webhook", "success": True}
    else:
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
            "price_gpt_per_1k_tokens": 0.005,
            "price_elevenlabs_per_1k_chars": 0.18,
            "price_dalle_per_image": 0.04,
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
            "price_gpt_per_1k_tokens": 0.005,
            "price_elevenlabs_per_1k_chars": 0.18,
            "price_dalle_per_image": 0.04,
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

# ============ VOICES ============

# Curated list of popular ElevenLabs voices (French-friendly)
CURATED_VOICES = [
    {"voice_id": "GBv7mTt0atIp3Br8iCZE", "name": "Thomas", "category": "premade", "labels": {"language": "French", "gender": "male", "accent": "French"}, "preview_url": "", "is_french": True},
    {"voice_id": "IKne3meq5aSn9XLyUdCD", "name": "Charlie", "category": "premade", "labels": {"language": "French", "gender": "male", "accent": "French"}, "preview_url": "", "is_french": True},
    {"voice_id": "onwK4e9ZLuTAKqWW03F9", "name": "Daniel", "category": "premade", "labels": {"language": "Multilingual", "gender": "male", "accent": "British"}, "preview_url": "", "is_french": False},
    {"voice_id": "pFZP5JQG7iQjIQuC4Bku", "name": "Lily", "category": "premade", "labels": {"language": "Multilingual", "gender": "female", "accent": "British"}, "preview_url": "", "is_french": False},
    {"voice_id": "TX3LPaxmHKxFdv7VOQHJ", "name": "Liam", "category": "premade", "labels": {"language": "Multilingual", "gender": "male", "accent": "American"}, "preview_url": "", "is_french": False},
    {"voice_id": "XB0fDUnXU5powFXDhCwa", "name": "Charlotte", "category": "premade", "labels": {"language": "Multilingual", "gender": "female", "accent": "Swedish"}, "preview_url": "", "is_french": False},
    {"voice_id": "pqHfZKP75CvOlQylNhV4", "name": "Bill", "category": "premade", "labels": {"language": "Multilingual", "gender": "male", "accent": "American"}, "preview_url": "", "is_french": False},
    {"voice_id": "nPczCjzI2devNBz1zQrb", "name": "Brian", "category": "premade", "labels": {"language": "Multilingual", "gender": "male", "accent": "American"}, "preview_url": "", "is_french": False},
]

@api_router.get("/voices")
async def get_voices(current_user: dict = Depends(get_current_user)):
    """Fetch available ElevenLabs voices. Tries API first, falls back to curated list."""
    elevenlabs_key = os.environ.get("ELEVENLABS_API_KEY")
    if not elevenlabs_key:
        raise HTTPException(status_code=500, detail="Clé ElevenLabs non configurée")

    try:
        async with httpx.AsyncClient(timeout=10.0) as http:
            resp = await http.get(
                "https://api.elevenlabs.io/v1/voices",
                headers={"xi-api-key": elevenlabs_key},
            )
            resp.raise_for_status()
            data = resp.json()

        voices = []
        for v in data.get("voices", []):
            labels = v.get("labels", {})
            lang = labels.get("language", "").lower()
            accent = labels.get("accent", "").lower()
            is_french = "french" in lang or "french" in accent or "français" in lang
            voices.append({
                "voice_id": v["voice_id"],
                "name": v["name"],
                "category": v.get("category", ""),
                "labels": labels,
                "preview_url": v.get("preview_url", ""),
                "is_french": is_french,
            })
        voices.sort(key=lambda x: (not x["is_french"], x["name"]))
        return {"voices": voices, "source": "api"}

    except Exception as e:
        logger.warning(f"ElevenLabs API unavailable ({e}), using curated voice list")
        return {"voices": CURATED_VOICES, "source": "curated"}

# ============ ROOT ============

@api_router.get("/")
async def root():
    return {"message": "Dossiers Nébrya API", "version": "1.0.0"}

# ============ FULL PRODUCTION ENDPOINTS ============

@api_router.post("/episodes/{episode_id}/start-full-production")
async def start_full_production(
    episode_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    """Start complete automated video production pipeline"""
    
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    # Check if production is already running
    if episode_id in active_productions:
        job = active_productions[episode_id]
        if job.get("status") == "running":
            return {"message": "Production déjà en cours", "job": job}
    
    # Store job reference
    active_productions[episode_id] = {
        "status": "running",
        "progress": 0,
        "current_step": "Initialisation...",
        "error": None
    }
    
    # Update episode status
    await db.episodes.update_one(
        {"id": episode_id},
        {"$set": {"status": "producing", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    await log_activity(
        action="full_production_started",
        entity_type="episode",
        entity_id=episode_id,
        entity_title=episode["title"],
        user_id=current_user["id"],
        user_name=current_user["name"]
    )
    
    # Start background production
    background_tasks.add_task(run_full_production, episode, current_user)
    
    return {"message": "Production complète lancée", "episode_id": episode_id}


async def run_full_production(episode: dict, user: dict):
    """Execute the full production pipeline in background"""
    from services.production_service import production_service, ProductionJob, AUDIO_DIR, IMAGES_DIR, VIDEOS_DIR, MUSIC_DIR
    from services.video_assembly import (
        create_scene_video, concatenate_videos, 
        add_background_music, add_intro_outro,
        burn_subtitles, get_audio_duration
    )
    
    # Fetch voice_id from settings
    settings = await db.settings.find_one({}, {"_id": 0})
    selected_voice_id = settings.get("voice_id") if settings else None
    
    # Create job from episode data
    job = ProductionJob(
        episode_id=episode["id"],
        title=episode["title"],
        description=episode["description"],
        category=episode["category"],
        tone=episode["tone"],
        duration=episode["duration"],
        format=episode["format"],
        status="running",
        progress=0,
        current_step="Initialisation..."
    )
    
    try:
        # Update progress helper — saves to BOTH memory and DB
        async def update_progress(progress: int, step: str):
            active_productions[job.episode_id] = {
                "status": "running",
                "progress": progress,
                "current_step": step,
                "error": None
            }
            # Persist to DB so progress survives restarts
            await db.episodes.update_one(
                {"id": job.episode_id},
                {"$set": {
                    "production_progress": progress,
                    "production_step": step,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        # Step 1: Generate script or use existing one (10%)
        existing_script = episode.get("script")
        if existing_script and existing_script.strip():
            await update_progress(5, "Utilisation du script existant...")
            job.script = existing_script
            await update_progress(10, "Script charge")
        else:
            await update_progress(5, "Generation du script avec GPT-4o...")
            job.script = await production_service.generate_script(job)
            # Save generated script to DB
            await db.episodes.update_one(
                {"id": job.episode_id},
                {"$set": {"script": job.script}}
            )
            await update_progress(10, "Script genere")
        
        # Step 2: Parse scenes (15%)
        await update_progress(15, "Analyse des scenes...")
        target_minutes = int(job.duration.split('-')[0]) if '-' in job.duration else 12
        job.scenes = production_service.parse_scenes(job.script, target_minutes)
        await update_progress(20, f"{len(job.scenes)} scenes identifiees")
        
        # Step 3: Generate voice for each scene (20-50%)
        await update_progress(25, "Generation de la narration vocale...")
        for i, scene in enumerate(job.scenes):
            progress = 25 + (i / len(job.scenes)) * 25
            await update_progress(int(progress), f"Voix scene {i+1}/{len(job.scenes)}...")
            
            audio_path = AUDIO_DIR / f"{job.episode_id}_scene_{i}.mp3"
            await production_service.generate_voice(scene.text, audio_path, voice_id=selected_voice_id)
            scene.audio_path = str(audio_path)
        
        await update_progress(50, "Narration vocale terminee")
        
        # Step 4: Generate images for each scene (50-75%)
        await update_progress(55, "Generation des images...")
        for i, scene in enumerate(job.scenes):
            progress = 50 + (i / len(job.scenes)) * 25
            await update_progress(int(progress), f"Image scene {i+1}/{len(job.scenes)}...")
            
            image_path = IMAGES_DIR / f"{job.episode_id}_scene_{i}.png"
            await production_service.generate_image(scene.image_prompt, image_path)
            scene.image_path = str(image_path)
        
        await update_progress(75, "Images generees")
        
        # Step 5: Create scene videos (75-90%)
        await update_progress(78, "Assemblage des scenes video...")
        scene_videos = []
        for i, scene in enumerate(job.scenes):
            progress = 75 + (i / len(job.scenes)) * 15
            await update_progress(int(progress), f"Video scene {i+1}/{len(job.scenes)}...")
            
            scene_video_path = VIDEOS_DIR / f"{job.episode_id}_scene_{i}.mp4"
            await asyncio.to_thread(
                create_scene_video,
                Path(scene.image_path),
                Path(scene.audio_path),
                scene_video_path,
                scene.text,
                i
            )
            scene_videos.append(scene_video_path)
        
        await update_progress(90, "Scenes video creees")
        
        # Step 6: Concatenate all scenes
        await update_progress(91, "Fusion des scenes...")
        concat_video = VIDEOS_DIR / f"{job.episode_id}_concat.mp4"
        await asyncio.to_thread(concatenate_videos, scene_videos, concat_video)
        
        # Step 6b: Burn subtitles onto concatenated video
        await update_progress(92, "Ajout des sous-titres...")
        subtitled_video = VIDEOS_DIR / f"{job.episode_id}_subtitled.mp4"
        scene_texts = [s.text for s in job.scenes]
        scene_durations = [get_audio_duration(Path(s.audio_path)) for s in job.scenes]
        await asyncio.to_thread(burn_subtitles, concat_video, subtitled_video, scene_texts, scene_durations)
        
        # Step 7: Add background music
        await update_progress(94, "Ajout de la musique d'ambiance...")
        music_path = MUSIC_DIR / "ambient_dark.mp3"
        with_music_video = VIDEOS_DIR / f"{job.episode_id}_music.mp4"
        if music_path.exists():
            await asyncio.to_thread(add_background_music, subtitled_video, music_path, with_music_video, 0.17)
        else:
            import shutil
            shutil.copy(subtitled_video, with_music_video)
        
        # Step 8: Add intro/outro
        await update_progress(96, "Ajout de l'introduction...")
        final_video = VIDEOS_DIR / f"{job.episode_id}_final.mp4"
        await asyncio.to_thread(add_intro_outro, with_music_video, final_video, job.title)
        
        job.video_path = str(final_video)
        
        # Step 9: Generate YouTube metadata
        await update_progress(98, "Generation des metadonnees YouTube...")
        yt_title, yt_desc, yt_tags = await production_service.generate_youtube_metadata(job)
        job.youtube_title = yt_title
        job.youtube_description = yt_desc
        job.youtube_tags = yt_tags
        
        # Update database
        await db.episodes.update_one(
            {"id": job.episode_id},
            {"$set": {
                "status": "completed",
                "video_path": job.video_path,
                "script": job.script,
                "youtube_metadata": {
                    "title": job.youtube_title,
                    "description": job.youtube_description,
                    "tags": job.youtube_tags
                },
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Log success
        await log_activity(
            action="full_production_completed",
            entity_type="episode",
            entity_id=job.episode_id,
            entity_title=job.title,
            user_id=user["id"],
            user_name=user["name"]
        )
        
        # Update final status
        active_productions[job.episode_id] = {
            "status": "completed",
            "progress": 100,
            "current_step": "Production terminée!",
            "video_path": job.video_path,
            "youtube_metadata": {
                "title": job.youtube_title,
                "description": job.youtube_description,
                "tags": job.youtube_tags
            },
            "error": None
        }
        
        # Cleanup temp files
        for vp in scene_videos:
            if vp.exists():
                vp.unlink()
        if concat_video.exists():
            concat_video.unlink()
        if with_music_video.exists() and with_music_video != final_video:
            with_music_video.unlink()
        
    except Exception as e:
        logger.error(f"Production error for {job.episode_id}: {str(e)}")
        
        # Update error status
        active_productions[job.episode_id] = {
            "status": "failed",
            "progress": active_productions.get(job.episode_id, {}).get("progress", 0),
            "current_step": "Erreur",
            "error": str(e)
        }
        
        # Update database
        await db.episodes.update_one(
            {"id": job.episode_id},
            {"$set": {
                "status": "failed",
                "production_error": str(e),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        await log_activity(
            action="full_production_failed",
            entity_type="episode",
            entity_id=job.episode_id,
            entity_title=f"{job.title} - {str(e)[:50]}",
            user_id=user["id"],
            user_name=user["name"]
        )


@api_router.get("/episodes/{episode_id}/production-status")
async def get_production_status(episode_id: str, current_user: dict = Depends(get_current_user)):
    """Get current production status and progress"""
    # First check in-memory (most up-to-date during active production)
    if episode_id in active_productions:
        return active_productions[episode_id]
    
    # Fallback to database
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Episode non trouve")
    
    if episode.get("video_path"):
        return {
            "status": "completed",
            "progress": 100,
            "current_step": "Production terminee",
            "video_path": episode.get("video_path"),
            "youtube_metadata": episode.get("youtube_metadata"),
            "error": None
        }
    
    # Check if DB has saved progress (from a previous run that was interrupted)
    if episode.get("production_progress") and episode.get("status") == "producing":
        return {
            "status": "running",
            "progress": episode.get("production_progress", 0),
            "current_step": episode.get("production_step", "En cours..."),
            "error": None
        }
    
    return {
        "status": episode.get("status", "draft"),
        "progress": 0,
        "current_step": "Non demarree",
        "error": episode.get("production_error")
    }


@api_router.get("/episodes/{episode_id}/download-video")
async def download_video(episode_id: str, token: Optional[str] = None, current_user: dict = None):
    """Download the produced video file
    
    Accepts token via:
    - Authorization header (normal API calls)
    - Query parameter ?token=xxx (for direct browser downloads)
    """
    # Handle token from query parameter for direct downloads
    if token and not current_user:
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
            user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0})
            if not user:
                raise HTTPException(status_code=401, detail="Utilisateur non trouvé")
        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expiré")
        except jwt.InvalidTokenError:
            raise HTTPException(status_code=401, detail="Token invalide")
    
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    video_path = episode.get("video_path")
    if not video_path or not Path(video_path).exists():
        raise HTTPException(status_code=404, detail="Vidéo non disponible")
    
    # Clean filename for download
    safe_title = "".join(c if c.isalnum() or c in ' -_' else '_' for c in episode['title'][:50])
    filename = f"{safe_title}.mp4"
    
    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename=filename,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )


@api_router.get("/episodes/{episode_id}/script")
async def get_episode_script(episode_id: str, current_user: dict = Depends(get_current_user)):
    """Get the generated script for an episode"""
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")
    
    return {
        "script": episode.get("script", ""),
        "youtube_metadata": episode.get("youtube_metadata", {})
    }

# ============ SCRIPT PREVIEW & EDIT ============

class ScriptUpdate(BaseModel):
    script: str

@api_router.post("/episodes/{episode_id}/generate-script-preview")
async def generate_script_preview(
    episode_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Generate script only (no production) and save it for preview/editing"""
    from services.production_service import production_service, ProductionJob

    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")

    try:
        job = ProductionJob(
            episode_id=episode["id"],
            title=episode["title"],
            description=episode["description"],
            category=episode["category"],
            tone=episode["tone"],
            duration=episode["duration"],
            format=episode["format"],
        )
        script = await production_service.generate_script(job)

        await db.episodes.update_one(
            {"id": episode_id},
            {"$set": {
                "script": script,
                "status": "script_ready",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )

        await log_activity(
            action="script_generated",
            entity_type="episode",
            entity_id=episode_id,
            entity_title=episode["title"],
            user_id=current_user["id"],
            user_name=current_user["name"]
        )

        return {"script": script, "status": "script_ready"}

    except Exception as e:
        logger.error(f"Script generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur lors de la génération du script: {str(e)}")


@api_router.put("/episodes/{episode_id}/script")
async def update_episode_script(
    episode_id: str,
    payload: ScriptUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update the script of an episode (user editing before production)"""
    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")

    await db.episodes.update_one(
        {"id": episode_id},
        {"$set": {
            "script": payload.script,
            "status": "script_ready",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )

    await log_activity(
        action="script_edited",
        entity_type="episode",
        entity_id=episode_id,
        entity_title=episode["title"],
        user_id=current_user["id"],
        user_name=current_user["name"]
    )

    return {"message": "Script mis à jour", "script": payload.script}


# ============ COST ESTIMATE ============

@api_router.get("/episodes/{episode_id}/cost-estimate")
async def get_cost_estimate(episode_id: str, current_user: dict = Depends(get_current_user)):
    """Calculate estimated production cost based on script content and unit prices from settings"""
    import re as _re

    episode = await db.episodes.find_one({"id": episode_id}, {"_id": 0})
    if not episode:
        raise HTTPException(status_code=404, detail="Épisode non trouvé")

    script = episode.get("script", "")
    if not script or not script.strip():
        return {"has_estimate": False, "message": "Aucun script disponible pour estimer le coût"}

    # Fetch pricing from settings
    settings = await db.settings.find_one({}, {"_id": 0}) or {}
    price_gpt = settings.get("price_gpt_per_1k_tokens", 0.005)
    price_tts = settings.get("price_elevenlabs_per_1k_chars", 0.18)
    price_img = settings.get("price_dalle_per_image", 0.04)

    # Parse script metrics
    char_count = len(script)
    word_count = len(script.split())
    # Count scenes
    scene_count = len(_re.findall(r'\[SCENE\s*\d+', script, _re.IGNORECASE))
    if scene_count == 0:
        # Fallback: count paragraphs > 50 chars
        scene_count = len([p for p in script.split('\n\n') if len(p.strip()) > 50])
    scene_count = max(scene_count, 1)

    # Clean text for TTS char count (remove markers)
    clean_for_tts = _re.sub(r'\[PAUSE\]', '...', script)
    clean_for_tts = _re.sub(r'\[SCENE[^\]]*\]', '', clean_for_tts)
    clean_for_tts = _re.sub(r'\s+', ' ', clean_for_tts).strip()
    tts_chars = len(clean_for_tts)

    # Estimate GPT tokens (~0.75 tokens per word for French text)
    estimated_tokens = int(word_count * 0.75)
    # GPT cost: prompt + response tokens (~2x script tokens for system prompt + response)
    gpt_tokens_total = estimated_tokens * 2
    gpt_cost = (gpt_tokens_total / 1000) * price_gpt

    # ElevenLabs cost
    tts_cost = (tts_chars / 1000) * price_tts

    # DALL-E cost (1 image per scene)
    dalle_cost = scene_count * price_img

    # Estimated duration (150 words/minute for French narration)
    estimated_duration_min = round(word_count / 150, 1)

    total_cost = round(gpt_cost + tts_cost + dalle_cost, 2)

    return {
        "has_estimate": True,
        "total_cost": total_cost,
        "currency": "EUR",
        "breakdown": [
            {
                "service": "GPT-4o (script)",
                "cost": round(gpt_cost, 3),
                "detail": f"~{gpt_tokens_total:,} tokens",
                "unit_price": f"{price_gpt}€ / 1k tokens",
                "already_paid": True,
            },
            {
                "service": "ElevenLabs (narration)",
                "cost": round(tts_cost, 3),
                "detail": f"{tts_chars:,} caractères",
                "unit_price": f"{price_tts}€ / 1k caractères",
                "already_paid": False,
            },
            {
                "service": "DALL-E (images)",
                "cost": round(dalle_cost, 3),
                "detail": f"{scene_count} images",
                "unit_price": f"{price_img}€ / image",
                "already_paid": False,
            },
        ],
        "metrics": {
            "word_count": word_count,
            "char_count": char_count,
            "tts_chars": tts_chars,
            "scene_count": scene_count,
            "estimated_duration_min": estimated_duration_min,
        },
    }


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

@app.on_event("startup")
async def startup_event():
    """Startup: install ffmpeg + recover stuck episodes"""
    import shutil
    # 1. Ensure ffmpeg
    if not shutil.which("ffprobe") or not shutil.which("ffmpeg"):
        logger.warning("ffmpeg/ffprobe not found - installing...")
        proc = await asyncio.create_subprocess_exec(
            "apt-get", "update", "-qq",
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL
        )
        await proc.wait()
        proc = await asyncio.create_subprocess_exec(
            "apt-get", "install", "-y", "ffmpeg", "-qq",
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL
        )
        await proc.wait()
        if shutil.which("ffprobe"):
            logger.info("ffmpeg/ffprobe installed successfully")
        else:
            logger.error("Failed to install ffmpeg/ffprobe")
    else:
        logger.info("ffmpeg/ffprobe already available")

    # 2. Recover stuck episodes (producing status with no active task)
    stuck = await db.episodes.count_documents({"status": "producing"})
    if stuck > 0:
        result = await db.episodes.update_many(
            {"status": "producing"},
            {"$set": {"status": "draft", "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
        logger.warning(f"Recovered {result.modified_count} stuck episodes (producing -> draft)")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
