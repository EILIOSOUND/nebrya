# Dossiers Nébrya - PRD (Product Requirements Document)

## Dernière mise à jour : 18 Mars 2026

## Original Problem Statement
Build a production-ready full-stack SaaS application named "Dossiers Nébrya" - a YouTube automation control system for producing 12–15 minute paranormal documentary episodes.

## User Personas
- **Content Creator (Admin)**: YouTube creators who produce paranormal documentary content and need to automate their production workflow.

## Core Requirements (Static)
1. **Authentication**: JWT-based login/register with secure password hashing
2. **Dashboard**: Episode metrics, production queue, activity log
3. **Episode Management**: Full CRUD with status workflow
4. **Production Pipeline**: Automated video production (Script → Voice → Images → Video)
5. **Settings**: Configuration for webhooks and test mode
6. **French UI**: All interface text in French

## Architecture

### Backend (FastAPI + MongoDB)
- `/api/auth/*` - Authentication endpoints
- `/api/episodes/*` - Episode CRUD + production triggers
- `/api/settings` - Configuration
- `/api/production-update` - n8n callback endpoint
- `/api/activity-logs` - Activity history
- `/api/stats` - Dashboard statistics

### Frontend (React + TailwindCSS)
- Dark premium SaaS aesthetic (#0B0B0F background)
- Electric blue primary (#2E5CFF)
- Neon pink secondary (#D946EF)
- Responsive sidebar navigation

---

## What's Been Implemented ✅

### Backend
- ✅ JWT authentication with bcrypt password hashing
- ✅ Episode CRUD with status workflow (draft → script_ready → producing → completed → uploaded → failed)
- ✅ Settings API for webhook configuration
- ✅ Production update callback with webhook secret validation
- ✅ Activity logging system
- ✅ Dashboard statistics API

### Full Production Pipeline (Internal - No n8n required)
- ✅ **Script Generation**: GPT-4o (factual, documentary style, structured in scenes)
- ✅ **Voice Synthesis**: ElevenLabs (eleven_multilingual_v2, voice Thomas FR, stability 0.5, similarity 0.75)
- ✅ **Image Generation**: DALL-E (gpt-image-1, cinematic dark style, 16:9)
- ✅ **Video Assembly**: FFmpeg (Ken Burns slow zoom, fade transitions, 1920x1080 MP4 H264)
- ✅ **Subtitles**: TikTok style (Montserrat Bold, white + black stroke, auto-sync)
- ✅ **Background Music**: Ambient dark (17% volume)
- ✅ **YouTube Metadata**: Auto-generated title/description/tags SEO

### Test Mode Feature
- ✅ When `test_mode: true` → bypasses webhook, runs internal pipeline
- ✅ When `test_mode: false` → sends to n8n webhook URL

### Frontend
- ✅ Login/Register pages with French UI
- ✅ Dashboard with bento-grid metrics layout
- ✅ Episodes list with search, filter, status badges
- ✅ Create episode form with category/tone selectors
- ✅ Episode detail page with edit dialog
- ✅ **Production Panel** with real-time progress tracking
- ✅ Settings page with webhook configuration + test mode toggle
- ✅ History page with activity timeline
- ✅ Responsive sidebar navigation

---

## Configuration actuelle

### Backend (.env)
```
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
CORS_ORIGINS="*"
EMERGENT_LLM_KEY=sk-emergent-dDeFa584cE34a39279
ELEVENLABS_API_KEY=sk_7de0bb66b43adf3c452ae1cf9e9eecfa136b189e166b92f5
```

### Production Pipeline Settings
| Composant | Configuration |
|-----------|---------------|
| LLM | GPT-4o, documentaire factuel, structuré en scènes |
| Voix | ElevenLabs eleven_multilingual_v2, voix Thomas (FR), stability 0.5, similarity 0.75 |
| Images | DALL-E gpt-image-1, style cinématique sombre, 16:9 |
| Vidéo | FFmpeg, Ken Burns (zoom lent), fade in/out, 1920x1080 MP4 H264 |
| Sous-titres | TikTok style, Montserrat Bold, blanc + contour noir, sync auto |
| Musique | Volume 17%, ambient dark |
| YouTube | Titre/description/tags SEO auto-générés |

---

## Bugs Corrigés

### 18 Mars 2026
1. ✅ `ffprobe` manquant → réinstallé FFmpeg
2. ✅ Téléchargement vidéo bloqué à 0% → ajout support token via URL query param

### 17 Mars 2026
1. ✅ Mode test ignoré → webhook appelé même en test mode → **CORRIGÉ**
2. ✅ Paramètre `music_volume` incorrect → `volume` → **CORRIGÉ**

---

## Prioritized Backlog

### P0 (Prochaine session)
- [ ] Tester une production complète de bout en bout
- [ ] Vérifier la qualité de la vidéo générée
- [ ] Ajouter l'upload YouTube automatique (OAuth2)

### P1 (High Priority)
- [ ] Sélecteur de voix ElevenLabs dans les paramètres
- [ ] Prévisualisation du script généré avant production
- [ ] Indicateur de coût estimé (tokens GPT + minutes ElevenLabs)

### P2 (Medium Priority)
- [ ] Rate limiting sur les endpoints
- [ ] Batch operations sur les épisodes
- [ ] Export des logs d'activité
- [ ] Graphiques Recharts sur le dashboard

### P3 (Low Priority)
- [ ] Multi-language support
- [ ] Team collaboration features

---

## Fichiers Clés

### Backend
- `/app/backend/server.py` - API principale
- `/app/backend/services/production_service.py` - Pipeline de production (GPT, ElevenLabs, DALL-E)
- `/app/backend/services/video_assembly.py` - Assemblage vidéo FFmpeg
- `/app/backend/.env` - Variables d'environnement

### Frontend
- `/app/frontend/src/App.js` - Routes principales
- `/app/frontend/src/pages/` - Pages (Dashboard, Episodes, Settings, etc.)
- `/app/frontend/src/components/ProductionPanel.js` - UI de production
- `/app/frontend/src/lib/api.js` - Client API

### Assets
- `/app/backend/production_assets/audio/` - Fichiers audio générés
- `/app/backend/production_assets/images/` - Images générées
- `/app/backend/production_assets/videos/` - Vidéos générées
- `/app/backend/production_assets/music/ambient_dark.mp3` - Musique d'ambiance

---

## Notes pour la reprise

1. **L'application fonctionne** - Login/Dashboard/Episodes/Settings OK
2. **Le pipeline est configuré** - GPT-4o, ElevenLabs, DALL-E, FFmpeg
3. **Mode test activé** - Les productions utilisent le pipeline interne (pas de webhook n8n)
4. **Prochaine étape** - Tester une production complète sur un nouvel épisode
