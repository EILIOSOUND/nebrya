# Dossiers Nébrya — PRD

## Problème original
Application SaaS full-stack "Dossiers Nébrya" pour automatiser la production de documentaires paranormaux YouTube (12-15 min).

## Architecture
- **Frontend**: React + TailwindCSS + Shadcn UI
- **Backend**: FastAPI + Motor (MongoDB async) + Pydantic
- **DB**: MongoDB
- **Intégrations**: OpenAI GPT-4o (script), DALL-E (images), ElevenLabs (voix), FFmpeg (assemblage vidéo)

## Fonctionnalités implémentées

### Pipeline de production automatisé (DONE)
- Génération de script GPT-4o (narratif, factuel + légendes)
- Synthèse vocale ElevenLabs (français, voix grave)
- Génération d'images DALL-E (cinématique, sombre, SANS TEXTE)
- Assemblage vidéo FFmpeg (scale/crop rapide, sous-titres brûlés, normalisation audio, MP4 faststart)
- Suivi de progression en temps réel (DB-backed)
- Auto-recovery des jobs interrompus au démarrage
- Téléchargement vidéo via Blob

### Authentification JWT (DONE)
- Register/Login avec bcrypt + JWT
- Protection des routes API

### Sélecteur de voix ElevenLabs (DONE - 10 août 2026)
- Endpoint `/api/voices` (API ElevenLabs ou liste curée en fallback)
- Sauvegarde `voice_id`/`voice_name` dans les paramètres
- Utilisation du `voice_id` sélectionné dans la production
- Dropdown + input personnalisé dans Settings.js

### Prévisualisation/édition du script (DONE - 10 août 2026)
- `POST /api/episodes/{id}/generate-script-preview` : génère le script seul (pas de production)
- `PUT /api/episodes/{id}/script` : sauvegarde le script modifié
- `GET /api/episodes/{id}/script` : récupère le script
- Panneau dans EpisodeDetail.js avec éditeur, compteur de mots, boutons Régénérer/Sauvegarder/Valider
- La production utilise le script existant si disponible (skip génération)

### CRUD Épisodes (DONE)
- Création, lecture, mise à jour, suppression
- Filtrage par statut, recherche
- Détail épisode avec chronologie

### Dashboard (DONE)
- Statistiques globales
- File de production
- Activité récente

### Paramètres (DONE)
- Configuration webhook n8n
- Mode test (pipeline interne vs webhook)
- Sélecteur de voix ElevenLabs

## Backlog (non implémenté)

### P1
- Upload automatique YouTube (YouTube Data API + Google Auth)

### P2
- Indicateur de coût estimé (tokens GPT + minutes ElevenLabs)
- Rate limiting et retry pour les appels API externes
- Dashboard analytics avec graphiques (Recharts)

### P3
- Support multi-langues
- Collaboration d'équipe
- Refactoring server.py en modules routes séparés

## Schéma DB
- **episodes**: id, title, description, category, tone, duration, format, status, script, video_path, youtube_url, youtube_metadata, production_progress, production_step, created_at, updated_at
- **settings**: id, webhook_url, webhook_secret, test_mode, voice_id, voice_name, updated_at
- **users**: id, email, name, password (hashed), role, created_at
- **activity_logs**: id, action, entity_type, entity_id, entity_title, user_id, user_name, created_at
