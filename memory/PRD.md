# Dossiers Nebrya - PRD (Product Requirements Document)

## Derniere mise a jour : 19 Mars 2026

## Original Problem Statement
Build a production-ready full-stack SaaS application named "Dossiers Nebrya" - a YouTube automation control system for producing 12-15 minute paranormal documentary episodes.

## User Personas
- **Content Creator (Admin)**: YouTube creators who produce paranormal documentary content and need to automate their production workflow.

## Core Requirements (Static)
1. **Authentication**: JWT-based login/register with secure password hashing
2. **Dashboard**: Episode metrics, production queue, activity log
3. **Episode Management**: Full CRUD with status workflow
4. **Production Pipeline**: Automated video production (Script -> Voice -> Images -> Video)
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

## What's Been Implemented

### Backend
- JWT authentication with bcrypt password hashing
- Episode CRUD with status workflow (draft -> script_ready -> producing -> completed -> uploaded -> failed)
- Settings API for webhook configuration
- Production update callback with webhook secret validation
- Activity logging system
- Dashboard statistics API

### Full Production Pipeline (Internal - No n8n required)
- **Script Generation**: GPT-4o (factual, documentary style, structured in scenes)
- **Voice Synthesis**: ElevenLabs (eleven_multilingual_v2, voice Thomas FR, stability 0.5, similarity 0.75)
- **Image Generation**: DALL-E (gpt-image-1, cinematic dark style, 16:9)
- **Video Assembly**: FFmpeg (Ken Burns slow zoom, fade transitions, 1920x1080 MP4 H264)
- **Subtitles**: TikTok style (Montserrat Bold, white + black stroke, auto-sync)
- **Background Music**: Ambient dark (17% volume)
- **YouTube Metadata**: Auto-generated title/description/tags SEO

### FFmpeg Permanent Fix (19 Mars 2026)
- **server.py startup event**: Auto-installs ffmpeg/ffprobe if missing at every server boot
- **video_assembly.py _ensure_ffmpeg()**: Guard function before all ffprobe/ffmpeg calls
- **video_assembly.py _run_ffmpeg()**: Wrapper with -threads 2 and nice -n 15 for CPU limiting

### Test Mode Feature
- When `test_mode: true` -> bypasses webhook, runs internal pipeline
- When `test_mode: false` -> sends to n8n webhook URL

### Frontend
- Login/Register pages with French UI
- Dashboard with bento-grid metrics layout
- Episodes list with search, filter, status badges
- Create episode form with category/tone selectors
- Episode detail page with edit dialog
- **Production Panel** with real-time progress tracking
- Settings page with webhook configuration + test mode toggle
- History page with activity timeline
- Responsive sidebar navigation

---

## Configuration actuelle

### Backend (.env)
```
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
CORS_ORIGINS="*"
EMERGENT_LLM_KEY=sk-emergent-...
ELEVENLABS_API_KEY=sk_...
```

### Production Pipeline Settings
| Composant | Configuration |
|-----------|---------------|
| LLM | GPT-4o, documentaire factuel, structure en scenes |
| Voix | ElevenLabs eleven_multilingual_v2, voix Thomas (FR), stability 0.5, similarity 0.75 |
| Images | DALL-E gpt-image-1, style cinematique sombre, 16:9 |
| Video | FFmpeg, Ken Burns (zoom lent), fade in/out, 1920x1080 MP4 H264 |
| Sous-titres | TikTok style, Montserrat Bold, blanc + contour noir, sync auto |
| Musique | Volume 17%, ambient dark |
| YouTube | Titre/description/tags SEO auto-generes |

---

## Bugs Corriges

### 19 Mars 2026
1. **P0 FIXED**: `ffprobe` manquant -> Solution permanente avec startup event + guard function
2. **P1 FIXED**: Haute consommation CPU FFmpeg -> Limite threads=2 + nice -n 15

### 18 Mars 2026
1. `ffprobe` manquant -> reinstalle FFmpeg (temporaire)
2. Telechargement video bloque a 0% -> ajout support token via URL query param

### 17 Mars 2026
1. Mode test ignore -> webhook appele meme en test mode -> CORRIGE
2. Parametre `music_volume` incorrect -> `volume` -> CORRIGE

---

## Prioritized Backlog

### P0 (Prochaine session)
- [x] Corriger ffprobe manquant (solution permanente)
- [x] Optimiser consommation CPU FFmpeg
- [ ] Tester une production complete de bout en bout
- [ ] Verifier la qualite de la video generee

### P1 (High Priority)
- [ ] Upload YouTube automatique (OAuth2 + Emergent Google Auth)
- [ ] Previsualisation du script genere avant production
- [ ] Selecteur de voix ElevenLabs dans les parametres
- [ ] Indicateur de cout estime (tokens GPT + minutes ElevenLabs)

### P2 (Medium Priority)
- [ ] Rate limiting sur les endpoints
- [ ] Batch operations sur les episodes
- [ ] Export des logs d'activite
- [ ] Graphiques Recharts sur le dashboard

### P3 (Low Priority)
- [ ] Multi-language support
- [ ] Team collaboration features

---

## Fichiers Cles

### Backend
- `/app/backend/server.py` - API principale + startup ffmpeg check
- `/app/backend/services/production_service.py` - Pipeline de production (GPT, ElevenLabs, DALL-E)
- `/app/backend/services/video_assembly.py` - Assemblage video FFmpeg avec guards et CPU limiting
- `/app/backend/.env` - Variables d'environnement

### Frontend
- `/app/frontend/src/App.js` - Routes principales
- `/app/frontend/src/pages/` - Pages (Dashboard, Episodes, Settings, etc.)
- `/app/frontend/src/components/ProductionPanel.js` - UI de production
- `/app/frontend/src/lib/api.js` - Client API

### Tests
- `/app/backend/tests/test_api_and_ffmpeg.py` - Tests regression API + FFmpeg

---

## Notes pour la reprise

1. **L'application fonctionne** - Login/Dashboard/Episodes/Settings OK
2. **Le pipeline est configure** - GPT-4o, ElevenLabs, DALL-E, FFmpeg
3. **Mode test active** - Les productions utilisent le pipeline interne (pas de webhook n8n)
4. **FFmpeg fix permanent** - Auto-install au demarrage + guard avant chaque appel
5. **CPU optimise** - FFmpeg limite a 2 threads avec priorite basse (nice -n 15)
6. **Prochaine etape** - Tester une production complete sur un nouvel episode
