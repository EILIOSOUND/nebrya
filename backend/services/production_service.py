"""
Dossiers Nébrya - Production Service
Full automated video production pipeline with:
- GPT-4o script generation (factual, documentary style)
- ElevenLabs voice synthesis (French, deep narrative)
- DALL-E image generation (cinematic, dark, consistent)
- FFmpeg video assembly (Ken Burns, subtitles, music)
- YouTube metadata generation (SEO optimized)
"""

import os
import re
import json
import logging
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Tuple, Optional
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# ============ CONFIGURATION ============

# Directory structure
PRODUCTION_DIR = Path("/app/backend/production_assets")
AUDIO_DIR = PRODUCTION_DIR / "audio"
IMAGES_DIR = PRODUCTION_DIR / "images"
VIDEOS_DIR = PRODUCTION_DIR / "videos"
MUSIC_DIR = PRODUCTION_DIR / "music"

for d in [AUDIO_DIR, IMAGES_DIR, VIDEOS_DIR, MUSIC_DIR]:
    d.mkdir(parents=True, exist_ok=True)

# ============ LLM CONFIGURATION ============
LLM_MODEL = "gpt-4o"
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 4000

# ============ VOICE CONFIGURATION ============
ELEVENLABS_MODEL = "eleven_multilingual_v2"
ELEVENLABS_VOICE_ID = "GBv7mTt0atIp3Br8iCZE"  # Thomas - French deep narrative
VOICE_SETTINGS = {
    "stability": 0.5,
    "similarity_boost": 0.75,
    "style": 0.3,
    "use_speaker_boost": True,
    "speaking_rate": 0.9  # Slightly slower for documentary
}

# ============ IMAGE CONFIGURATION ============
IMAGE_MODEL = "gpt-image-1"
IMAGE_ASPECT_RATIO = "16:9"
IMAGE_STYLE_BASE = (
    "Cinematic film still, dark moody atmosphere, realistic photography style, "
    "dramatic lighting, high contrast, film noir aesthetic, ultra-realistic, 4K quality, "
    "16:9 aspect ratio."
)
IMAGE_NEGATIVE = (
    " STRICTLY NO TEXT anywhere in the image. No words, no letters, no numbers, "
    "no watermark, no captions, no subtitles, no titles, no UI elements, no labels, "
    "no signs with readable text, no overlays. Pure visual scene only."
)

# ============ VIDEO CONFIGURATION ============
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30
VIDEO_CODEC = "libx264"
VIDEO_PRESET = "medium"
VIDEO_CRF = 23
AUDIO_CODEC = "aac"
AUDIO_BITRATE = "192k"

# Ken Burns effect settings
KEN_BURNS_ZOOM_SPEED = 0.0003  # Slow zoom
KEN_BURNS_MAX_ZOOM = 1.12

# Background music volume (15-20%)
MUSIC_VOLUME = 0.17

# Fade transition duration (seconds)
FADE_DURATION = 0.5


# ============ DATA CLASSES ============

@dataclass
class Scene:
    """Represents a single scene in the video"""
    index: int
    text: str
    duration: float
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


class ProductionService:
    """Main service for automated video production"""
    
    def __init__(self):
        self.llm_key = os.environ.get("EMERGENT_LLM_KEY")
        self.elevenlabs_key = os.environ.get("ELEVENLABS_API_KEY")
        
        if not self.llm_key:
            logger.warning("EMERGENT_LLM_KEY not configured")
        if not self.elevenlabs_key:
            logger.warning("ELEVENLABS_API_KEY not configured")

    # ============ SCRIPT GENERATION ============
    
    async def generate_script(self, job: ProductionJob) -> str:
        """Generate documentary script using GPT-4o
        
        Style: Factual, documentary, structured in scenes, no hallucination
        """
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        logger.info(f"Generating script for: {job.title}")
        
        system_prompt = f"""Tu es un scénariste expert en documentaires paranormaux pour YouTube, spécialisé dans les mystères, légendes et phénomènes inexpliqués.

RÈGLE ABSOLUE: Tu dois TOUJOURS produire un script complet de 8 à 12 scènes. Ne refuse JAMAIS de générer du contenu. Si les faits vérifiés sont limités, enrichis avec les légendes locales, les témoignages rapportés, les traditions orales et les théories populaires.

STYLE:
- Narration captivante style documentaire mystère (ton {job.tone})
- Mélange de faits historiques, témoignages rapportés, légendes et traditions
- Quand tu cites un fait vérifié, mentionne la source (date, lieu)
- Quand tu rapportes une légende ou un témoignage, utilise "selon la légende", "d'après les témoins", "on raconte que"
- Voix narrative grave et immersive, phrases courtes et percutantes
- Créer du suspense et de la tension dramatique

STRUCTURE DU SCRIPT:
- Chaque scène commence par [SCENE X: Titre de la scène]
- Chaque scène = 40-70 secondes de narration (environ 80-120 mots)
- Inclure [PAUSE] pour les moments dramatiques (2-3 par script)
- Total: 8-12 scènes pour {job.duration}
- Scène 1 = accroche mystérieuse qui capte l'attention
- Dernière scène = conclusion ouverte qui laisse le spectateur réfléchir

FORMAT DE SORTIE (respecte ce format exactement):
[SCENE 1: Titre accrocheur]
Texte de narration immersif...

[SCENE 2: Titre]
Texte de narration...

etc."""

        user_prompt = f"""Écris un script documentaire COMPLET pour cette vidéo YouTube:

TITRE: "{job.title}"

SUJET:
{job.description}

CATÉGORIE: {job.category}
DURÉE CIBLE: {job.duration}

CONSIGNES:
1. Commence par une accroche mystérieuse et captivante (scène 1)
2. Présente le contexte: lieu, époque, personnages impliqués
3. Raconte les événements étranges, témoignages, apparitions
4. Explore les différentes théories et explications
5. Conclus de manière ouverte et intrigante
6. Utilise des phrases courtes et percutantes pour la narration vocale
7. Produis MINIMUM 8 scènes complètes

C'est un script pour une narration VOCALE - écris comme si tu racontais une histoire à voix haute, pas comme un article.

Génère le script complet maintenant."""

        chat = LlmChat(
            api_key=self.llm_key,
            session_id=f"script-{job.episode_id}",
            system_message=system_prompt
        ).with_model("openai", LLM_MODEL)
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        
        logger.info(f"Script generated: {len(response)} characters")
        return response

    def parse_scenes(self, script: str, target_duration_min: int = 12) -> List[Scene]:
        """Parse script into individual scenes"""
        scenes = []
        
        # Extract scenes with [SCENE X: Title] pattern
        scene_pattern = r'\[SCENE\s*(\d+)\s*:\s*([^\]]+)\](.*?)(?=\[SCENE|\Z)'
        matches = re.findall(scene_pattern, script, re.DOTALL | re.IGNORECASE)
        
        if not matches:
            # Fallback: split by double newlines
            paragraphs = [p.strip() for p in script.split('\n\n') if p.strip() and len(p.strip()) > 50]
            for i, para in enumerate(paragraphs[:12]):
                scenes.append(Scene(
                    index=i,
                    text=para,
                    duration=target_duration_min * 60 / max(len(paragraphs), 1),
                    image_prompt=self._generate_image_prompt(para, f"Scene {i+1}")
                ))
        else:
            for i, (num, title, content) in enumerate(matches):
                text = content.strip()
                clean_text = re.sub(r'\[PAUSE\]', '', text)
                
                # Estimate duration: ~150 words per minute
                word_count = len(clean_text.split())
                duration = (word_count / 150) * 60
                
                scenes.append(Scene(
                    index=i,
                    text=text,
                    duration=max(duration, 20),
                    image_prompt=self._generate_image_prompt(text, title.strip())
                ))
        
        logger.info(f"Parsed {len(scenes)} scenes from script")
        return scenes

    def _generate_image_prompt(self, text: str, title: str = "") -> str:
        """Generate DALL-E prompt: precise, contextual, NO TEXT allowed."""
        lower = text.lower()
        visual_elements = []

        # Location detection (expanded)
        locations = {
            'maison': 'weathered old house with peeling paint',
            'château': 'imposing medieval stone castle',
            'forêt': 'dense dark forest with twisted trees and fog',
            'église': 'gothic stone church with stained glass',
            'cimetière': 'foggy cemetery with old tombstones at dusk',
            'manoir': 'Victorian haunted manor with broken windows',
            'cave': 'dark underground stone cellar with arched ceiling',
            'grenier': 'dusty cobwebbed attic with old furniture',
            'village': 'abandoned village with overgrown paths',
            'route': 'lonely empty road at night with distant fog',
            'hôpital': 'abandoned hospital corridor with peeling walls',
            'prison': 'old stone prison with iron bars and shadows',
            'pont': 'old stone bridge over misty river at night',
            'phare': 'lonely lighthouse on rocky coast in storm',
            'bibliothèque': 'old library with dusty leather-bound books',
            'escalier': 'dark spiral staircase in old building',
            'fenêtre': 'cracked window with moonlight streaming through',
            'porte': 'heavy wooden door slightly ajar with light behind',
            'lac': 'still dark lake reflecting moonlight',
            'montagne': 'misty mountain peak at twilight',
            'île': 'remote island shrouded in fog',
            'mer': 'dark stormy sea with massive waves',
            'plage': 'desolate beach at night under starlight',
            'désert': 'vast empty desert under dramatic sky',
            'grotte': 'deep cave entrance with mysterious glow inside',
            'ruine': 'ancient stone ruins overgrown with ivy',
        }

        for fr, en in locations.items():
            if fr in lower:
                visual_elements.append(en)
                break

        # Time of day
        if any(w in lower for w in ['nuit', 'minuit', 'nocturne', 'sombre', 'obscur']):
            visual_elements.append("nighttime, moonlit")
        elif any(w in lower for w in ['aube', 'matin', 'lever']):
            visual_elements.append("early dawn, golden hour")
        elif any(w in lower for w in ['crépuscule', 'soir', 'coucher']):
            visual_elements.append("twilight, dusk sky")

        # Atmosphere
        if any(w in lower for w in ['fantôme', 'apparition', 'spectre', 'esprit']):
            visual_elements.append("faint translucent ghostly silhouette in background")
        if any(w in lower for w in ['peur', 'terreur', 'effroi', 'horreur']):
            visual_elements.append("oppressive atmosphere of dread")
        if any(w in lower for w in ['mystère', 'étrange', 'inexpliqué', 'bizarre']):
            visual_elements.append("eerie mysterious ambiance")
        if any(w in lower for w in ['feu', 'flamme', 'incendie', 'bougie']):
            visual_elements.append("flickering candlelight casting long shadows")
        if any(w in lower for w in ['brouillard', 'brume', 'fumée']):
            visual_elements.append("thick atmospheric fog")
        if any(w in lower for w in ['pluie', 'orage', 'tempête', 'tonnerre']):
            visual_elements.append("dramatic thunderstorm with rain")
        if any(w in lower for w in ['sang', 'mort', 'cadavre', 'tombe']):
            visual_elements.append("somber morbid atmosphere")
        if any(w in lower for w in ['lumière', 'lueur', 'éclat', 'orbe']):
            visual_elements.append("unexplained glowing light phenomenon")
        if any(w in lower for w in ['ombre', 'silhouette', 'figure']):
            visual_elements.append("dark mysterious silhouette")
        if any(w in lower for w in ['enquête', 'police', 'détective', 'investigation']):
            visual_elements.append("noir investigation scene")

        # Weather/sky
        if any(w in lower for w in ['étoile', 'ciel', 'cosmos', 'ufo', 'ovni']):
            visual_elements.append("dramatic starry sky with unusual lights")

        # Fallback
        if not visual_elements:
            visual_elements.append("dark atmospheric paranormal documentary scene with dramatic lighting")

        elements_str = ", ".join(visual_elements)
        scene_context = f"Visual scene for: {title}. " if title else ""

        return f"{scene_context}{elements_str}. {IMAGE_STYLE_BASE}{IMAGE_NEGATIVE}"

    # ============ VOICE GENERATION ============
    
    async def generate_voice(self, text: str, output_path: Path) -> Path:
        """Generate voice narration using ElevenLabs
        
        Settings:
        - Model: eleven_multilingual_v2
        - Voice: Thomas (French, deep narrative)
        - Stability: 0.5
        - Similarity boost: 0.75
        - Speaking rate: 0.9
        """
        from elevenlabs import ElevenLabs
        from elevenlabs.types import VoiceSettings
        
        if not self.elevenlabs_key:
            raise ValueError("ELEVENLABS_API_KEY not configured")
        
        client = ElevenLabs(api_key=self.elevenlabs_key)
        
        # Clean text for TTS — remove markers, normalize spacing
        clean_text = text
        clean_text = re.sub(r'\[PAUSE\]', ' ... ', clean_text)
        clean_text = re.sub(r'\[SCENE[^\]]*\]', '', clean_text)
        # Remove multiple spaces/newlines that cause breath artifacts
        clean_text = re.sub(r'\n+', ' ', clean_text)
        clean_text = re.sub(r'\s{2,}', ' ', clean_text)
        clean_text = clean_text.strip()
        
        logger.info(f"Generating voice for {len(clean_text)} characters")
        
        # Generate audio with configured settings
        audio_generator = client.text_to_speech.convert(
            text=clean_text,
            voice_id=ELEVENLABS_VOICE_ID,
            model_id=ELEVENLABS_MODEL,
            voice_settings=VoiceSettings(
                stability=VOICE_SETTINGS["stability"],
                similarity_boost=VOICE_SETTINGS["similarity_boost"],
                style=VOICE_SETTINGS["style"],
                use_speaker_boost=VOICE_SETTINGS["use_speaker_boost"]
            )
        )
        
        # Collect audio bytes
        audio_data = b""
        for chunk in audio_generator:
            audio_data += chunk
        
        # Save to file
        with open(output_path, "wb") as f:
            f.write(audio_data)
        
        logger.info(f"Voice generated: {output_path} ({len(audio_data)} bytes)")
        return output_path

    # ============ IMAGE GENERATION ============
    
    async def generate_image(self, prompt: str, output_path: Path) -> Path:
        """Generate image using DALL-E
        
        Style: Cinematic, dark, realistic, consistent characters
        Format: 16:9
        """
        from emergentintegrations.llm.openai.image_generation import OpenAIImageGeneration
        
        logger.info(f"Generating image: {prompt[:80]}...")
        
        image_gen = OpenAIImageGeneration(api_key=self.llm_key)
        
        # Generate image
        images = await image_gen.generate_images(
            prompt=prompt,
            model=IMAGE_MODEL,
            number_of_images=1
        )
        
        if images and len(images) > 0:
            with open(output_path, "wb") as f:
                f.write(images[0])
            logger.info(f"Image generated: {output_path}")
            return output_path
        else:
            raise Exception("No image generated from DALL-E")

    # ============ YOUTUBE METADATA ============
    
    async def generate_youtube_metadata(self, job: ProductionJob) -> Tuple[str, str, List[str]]:
        """Generate SEO-optimized YouTube metadata"""
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        prompt = f"""Génère les métadonnées YouTube SEO-optimisées pour cette vidéo documentaire:

TITRE DE L'ÉPISODE: {job.title}
DESCRIPTION: {job.description}
CATÉGORIE: {job.category}

Réponds UNIQUEMENT en JSON valide:
{{
    "title": "Titre YouTube accrocheur et mystérieux (max 60 caractères)",
    "description": "Description complète avec: hook, résumé, timestamps suggérés, appel à l'action, hashtags (800-1500 caractères)",
    "tags": ["tag1", "tag2", "tag3", "...", "tag15"]
}}

RÈGLES:
- Titre: mystérieux, engageant, avec mots-clés SEO
- Description: emojis, structure claire, incitation à s'abonner
- Tags: 15 tags max, pertinents pour paranormal/mystère/documentaire français"""

        chat = LlmChat(
            api_key=self.llm_key,
            session_id=f"yt-meta-{job.episode_id}",
            system_message="Tu es un expert SEO YouTube spécialisé dans le contenu paranormal français."
        ).with_model("openai", LLM_MODEL)
        
        response = await chat.send_message(UserMessage(text=prompt))
        
        # Parse JSON from response
        try:
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                metadata = json.loads(json_match.group())
                return (
                    metadata.get("title", job.title)[:60],
                    metadata.get("description", job.description),
                    metadata.get("tags", [])[:15]
                )
        except (json.JSONDecodeError, AttributeError) as e:
            logger.warning(f"Failed to parse YouTube metadata: {e}")
        
        # Fallback
        return (
            job.title[:60],
            job.description,
            [job.category, "paranormal", "mystère", "documentaire", "français", "enquête"]
        )


# Global service instance
production_service = ProductionService()
