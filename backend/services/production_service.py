"""
Dossiers Nébrya - Production Service
Handles complete video production pipeline:
- Script generation with GPT-4o
- Voice synthesis with ElevenLabs
- Image generation with DALL-E
- Video assembly with FFmpeg (Ken Burns, subtitles, music)
- YouTube upload
"""

import os
import io
import re
import json
import asyncio
import base64
import subprocess
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# ============ DATA CLASSES ============

@dataclass
class Scene:
    """Represents a single scene in the video"""
    index: int
    text: str
    duration: float  # seconds
    image_prompt: str
    image_path: Optional[str] = None
    audio_path: Optional[str] = None

@dataclass
class ProductionJob:
    """Complete production job data"""
    episode_id: str
    title: str
    description: str
    category: str
    tone: str
    duration: str
    format: str
    status: str = "pending"
    progress: int = 0
    current_step: str = ""
    script: str = ""
    scenes: List[Scene] = None
    audio_path: Optional[str] = None
    video_path: Optional[str] = None
    youtube_url: Optional[str] = None
    youtube_title: Optional[str] = None
    youtube_description: Optional[str] = None
    youtube_tags: List[str] = None
    error: Optional[str] = None
    
    def __post_init__(self):
        if self.scenes is None:
            self.scenes = []
        if self.youtube_tags is None:
            self.youtube_tags = []

# ============ CONFIGURATION ============

PRODUCTION_DIR = Path("/app/backend/production_assets")
AUDIO_DIR = PRODUCTION_DIR / "audio"
IMAGES_DIR = PRODUCTION_DIR / "images"
VIDEOS_DIR = PRODUCTION_DIR / "videos"
MUSIC_DIR = PRODUCTION_DIR / "music"

# Ensure directories exist
for d in [AUDIO_DIR, IMAGES_DIR, VIDEOS_DIR, MUSIC_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# Video settings for vertical format (TikTok/Shorts style)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30

# ElevenLabs French voices (deep storytelling)
ELEVENLABS_VOICES = {
    "thomas": "GBv7mTt0atIp3Br8iCZE",  # Thomas - French male, deep
    "adam": "pNInz6obpgDQGcFmaJgB",    # Adam - Deep male
    "antoine": "Z8Rl8SvUqKLbfCJzWH0v",  # Antoine - French narrator
}
DEFAULT_VOICE = "thomas"

# Image style for consistent visuals
IMAGE_STYLE_PROMPT = """Style: Cinematic, dark, mysterious, high contrast, 
dramatic lighting, film noir aesthetic, paranormal documentary style, 
ultra-realistic, 4K quality, vertical format 9:16 aspect ratio."""


class ProductionService:
    """Main service for video production"""
    
    def __init__(self):
        self.llm_key = os.environ.get("EMERGENT_LLM_KEY")
        self.elevenlabs_key = os.environ.get("ELEVENLABS_API_KEY")
        
    async def generate_script(self, job: ProductionJob) -> str:
        """Generate documentary script using GPT-4o with fact-checking"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        logger.info(f"Generating script for episode: {job.title}")
        
        system_prompt = f"""Tu es un scénariste expert en documentaires paranormaux pour YouTube.
Tu écris des scripts captivants basés UNIQUEMENT sur des faits réels et vérifiables.

RÈGLES IMPORTANTES:
1. UNIQUEMENT des faits historiques vérifiables - pas d'invention
2. Cite les sources quand c'est possible (dates, lieux, témoins)
3. Utilise un ton {job.tone} adapté au paranormal
4. Structure claire avec des scènes distinctes
5. Narration immersive qui captive l'audience
6. Durée cible: {job.duration}
7. Format: {job.format}

STRUCTURE DU SCRIPT:
- Chaque scène commence par [SCENE X: titre de la scène]
- Chaque scène dure environ 30-60 secondes de narration
- Inclure des pauses dramatiques avec [PAUSE]
- Terminer chaque scène par une transition vers la suivante"""

        user_prompt = f"""Écris un script complet pour un documentaire paranormal intitulé: "{job.title}"

CONTEXTE DU CAS:
{job.description}

CATÉGORIE: {job.category}

Le script doit:
1. Commencer par une accroche captivante (30 secondes)
2. Présenter le contexte historique avec des FAITS VÉRIFIABLES
3. Détailler les témoignages et preuves connues
4. Analyser les différentes théories
5. Conclure de manière ouverte et mystérieuse

Génère un script d'environ 8-12 scènes pour une vidéo de {job.duration}."""

        chat = LlmChat(
            api_key=self.llm_key,
            session_id=f"script-{job.episode_id}",
            system_message=system_prompt
        ).with_model("openai", "gpt-4o")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        
        return response

    def parse_scenes(self, script: str, target_duration_min: int = 12) -> List[Scene]:
        """Parse script into individual scenes"""
        scenes = []
        
        # Split by [SCENE X: ...] pattern
        scene_pattern = r'\[SCENE\s*(\d+)\s*:\s*([^\]]+)\](.*?)(?=\[SCENE|\Z)'
        matches = re.findall(scene_pattern, script, re.DOTALL | re.IGNORECASE)
        
        if not matches:
            # Fallback: split by paragraphs
            paragraphs = [p.strip() for p in script.split('\n\n') if p.strip()]
            for i, para in enumerate(paragraphs[:12]):  # Max 12 scenes
                scenes.append(Scene(
                    index=i,
                    text=para,
                    duration=target_duration_min * 60 / len(paragraphs),
                    image_prompt=self._generate_image_prompt(para)
                ))
        else:
            total_words = sum(len(m[2]) for m in matches)
            
            for i, (num, title, content) in enumerate(matches):
                text = content.strip()
                # Remove [PAUSE] markers for duration calculation
                clean_text = re.sub(r'\[PAUSE\]', '', text)
                
                # Estimate duration based on text length (average speaking rate ~150 words/min)
                word_count = len(clean_text.split())
                duration = (word_count / 150) * 60  # Convert to seconds
                
                scenes.append(Scene(
                    index=i,
                    text=text,
                    duration=max(duration, 20),  # Minimum 20 seconds per scene
                    image_prompt=self._generate_image_prompt(text, title)
                ))
        
        return scenes

    def _generate_image_prompt(self, text: str, title: str = "") -> str:
        """Generate DALL-E prompt from scene text"""
        # Extract key visual elements
        keywords = []
        
        # Location keywords
        locations = re.findall(r'\b(maison|château|forêt|église|cimetière|manoir|cave|grenier|rue|village|ville)\b', text.lower())
        keywords.extend(locations[:2])
        
        # Atmosphere keywords
        if any(word in text.lower() for word in ['nuit', 'sombre', 'obscur', 'ténèbres']):
            keywords.append("night scene")
        if any(word in text.lower() for word in ['fantôme', 'apparition', 'spectre', 'esprit']):
            keywords.append("ghostly presence")
        if any(word in text.lower() for word in ['mystère', 'étrange', 'inexpliqué']):
            keywords.append("mysterious atmosphere")
            
        # Create prompt
        base_prompt = f"Scene: {title}. " if title else ""
        visual_elements = ", ".join(keywords) if keywords else "paranormal scene"
        
        return f"{base_prompt}{visual_elements}. {IMAGE_STYLE_PROMPT}"

    async def generate_voice(self, text: str, output_path: Path, voice_id: str = None) -> Path:
        """Generate voice narration using ElevenLabs"""
        from elevenlabs import ElevenLabs
        from elevenlabs.types import VoiceSettings
        
        if not self.elevenlabs_key:
            raise ValueError("ELEVENLABS_API_KEY not configured")
        
        client = ElevenLabs(api_key=self.elevenlabs_key)
        
        # Clean text for TTS
        clean_text = re.sub(r'\[PAUSE\]', '...', text)
        clean_text = re.sub(r'\[SCENE[^\]]*\]', '', clean_text)
        
        voice = voice_id or ELEVENLABS_VOICES.get(DEFAULT_VOICE)
        
        # Generate audio
        audio_generator = client.text_to_speech.convert(
            text=clean_text,
            voice_id=voice,
            model_id="eleven_multilingual_v2",
            voice_settings=VoiceSettings(
                stability=0.6,
                similarity_boost=0.8,
                style=0.3,
                use_speaker_boost=True
            )
        )
        
        # Collect audio bytes
        audio_data = b""
        for chunk in audio_generator:
            audio_data += chunk
        
        # Save to file
        with open(output_path, "wb") as f:
            f.write(audio_data)
        
        logger.info(f"Generated voice audio: {output_path}")
        return output_path

    async def generate_image(self, prompt: str, output_path: Path) -> Path:
        """Generate image using DALL-E"""
        from emergentintegrations.llm.openai.image_generation import OpenAIImageGeneration
        
        logger.info(f"Generating image: {prompt[:50]}...")
        
        image_gen = OpenAIImageGeneration(api_key=self.llm_key)
        
        # Generate image
        images = await image_gen.generate_images(
            prompt=prompt,
            model="gpt-image-1",
            number_of_images=1
        )
        
        if images and len(images) > 0:
            with open(output_path, "wb") as f:
                f.write(images[0])
            logger.info(f"Generated image: {output_path}")
            return output_path
        else:
            raise Exception("No image generated")

    async def generate_youtube_metadata(self, job: ProductionJob) -> Tuple[str, str, List[str]]:
        """Generate SEO-optimized YouTube metadata"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        prompt = f"""Génère les métadonnées YouTube optimisées SEO pour cette vidéo:

Titre de l'épisode: {job.title}
Description: {job.description}
Catégorie: {job.category}

Génère en JSON:
{{
    "title": "Titre YouTube accrocheur (max 60 caractères)",
    "description": "Description YouTube complète avec appel à l'action, timestamps, liens (500-1000 caractères)",
    "tags": ["liste", "de", "tags", "pertinents", "max 15 tags"]
}}

Le titre doit être mystérieux et engageant.
La description doit inclure des emojis et une structure claire.
Les tags doivent cibler le paranormal, mystère, documentaire français."""

        chat = LlmChat(
            api_key=self.llm_key,
            session_id=f"yt-meta-{job.episode_id}",
            system_message="Tu es un expert SEO YouTube spécialisé dans le contenu paranormal."
        ).with_model("openai", "gpt-4o")
        
        response = await chat.send_message(UserMessage(text=prompt))
        
        # Parse JSON response
        try:
            # Find JSON in response
            json_match = re.search(r'\{[^{}]*\}', response, re.DOTALL)
            if json_match:
                metadata = json.loads(json_match.group())
                return (
                    metadata.get("title", job.title),
                    metadata.get("description", job.description),
                    metadata.get("tags", [job.category, "paranormal", "mystère"])
                )
        except json.JSONDecodeError:
            pass
        
        # Fallback
        return (job.title, job.description, [job.category, "paranormal", "mystère", "documentaire"])


# Global service instance
production_service = ProductionService()
