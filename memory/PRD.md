# Dossiers Nebrya - PRD

## Derniere mise a jour : 10 Aout 2026

## Problem Statement
SaaS "Dossiers Nebrya" - automated YouTube paranormal documentary production (12-15 min episodes).
FastAPI backend + React frontend + MongoDB. UI in French.

## Architecture
- Backend: FastAPI + Motor (async MongoDB) + PyJWT auth
- Frontend: React + TailwindCSS + Shadcn UI
- Integrations: OpenAI GPT-4o (scripts), DALL-E (images), ElevenLabs (voice), FFmpeg (video)
- Production pipeline: Script -> Voice -> Images -> Scene videos -> Concat -> Subtitles -> Music -> Intro -> Final MP4

## What's Implemented
- JWT authentication (register/login)
- Episode CRUD with status workflow
- Dashboard with stats
- Settings (webhook config, test mode)
- Activity logs / History
- Full internal production pipeline (no n8n)
- Production progress bar (7-step visual pipeline with timer)
- Progress saved to DB (survives restarts)
- Startup recovery for stuck episodes
- Video download (fetch + blob)

## Production Pipeline Details
| Step | Tech | Duration |
|------|------|----------|
| Script | GPT-4o | ~10s |
| Voice (per scene) | ElevenLabs | ~5s |
| Images (per scene) | DALL-E | ~15s |
| Scene video | FFmpeg scale+crop | ~13s |
| Concat | FFmpeg filter_complex | ~30s |
| Subtitles | FFmpeg ASS burn (1 pass) | ~30s |
| Music | FFmpeg amix normalize=0 | ~10s |
| Intro | FFmpeg drawtext + concat copy | ~5s |
| **Total (9 scenes)** | | **~10-12 min** |

## Bugs Fixed (10 Aout 2026)
1. **P0: No voice audio** - amix normalize divided volume by 2. Fix: normalize=0
2. **P0: 16min/scene rendering** - zoompan filter too slow. Fix: replaced with scale+crop (~13s)
3. **P0: Subtitles slow** - ASS rendered per-scene. Fix: burn once on final concat
4. **P0: Intro re-encoded entire video** - filter_complex concat. Fix: separate intro clip + stream copy
5. **P0: Corrupt MP4** - moov atom missing. Fix: movflags +faststart + validation
6. **P0: ffprobe missing** - not persistent. Fix: startup auto-install + guard
7. **P1: Server unresponsive during render** - Fix: asyncio.to_thread for FFmpeg calls
8. **P1: Episodes stuck in "producing"** - Fix: startup recovery resets to draft
9. **P1: Progress lost on restart** - Fix: saved to DB at each step

## Prioritized Backlog
### P1
- [ ] Upload YouTube automatique (OAuth2 + Emergent Google Auth)
- [ ] Previsualisation du script avant production
- [ ] Selecteur de voix ElevenLabs

### P2
- [ ] Indicateur de cout estime
- [ ] Graphiques analytics (Recharts)
- [ ] Rate limiting + retry API
- [ ] Batch operations

### P3
- [ ] Multi-language
- [ ] Team collaboration

## Key Files
- /app/backend/server.py - API + production orchestration
- /app/backend/services/video_assembly.py - FFmpeg rendering
- /app/backend/services/production_service.py - GPT/ElevenLabs/DALL-E
- /app/frontend/src/components/ProductionPanel.js - Progress UI
- /app/backend/tests/test_video_assembly.py - Video assembly tests
- /app/backend/tests/test_api_endpoints.py - API tests

## Configuration
- Backend: MONGO_URL, DB_NAME, EMERGENT_LLM_KEY, ELEVENLABS_API_KEY in .env
- Frontend: REACT_APP_BACKEND_URL in .env
