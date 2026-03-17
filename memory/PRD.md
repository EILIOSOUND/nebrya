# Dossiers Nébrya - PRD (Product Requirements Document)

## Original Problem Statement
Build a production-ready full-stack SaaS application named "Dossiers Nébrya" - a YouTube automation control system for producing 12–15 minute paranormal documentary episodes.

## User Personas
- **Content Creator (Admin)**: YouTube creators who produce paranormal documentary content and need to automate their production workflow through n8n integration.

## Core Requirements (Static)
1. **Authentication**: JWT-based login/register with secure password hashing
2. **Dashboard**: Episode metrics, production queue, activity log
3. **Episode Management**: Full CRUD with status workflow
4. **Webhook Integration**: Configurable n8n webhook triggers
5. **Settings**: Webhook URL/secret configuration, test mode toggle
6. **French UI**: All interface text in French

## Architecture

### Backend (FastAPI + MongoDB)
- `/api/auth/*` - Authentication endpoints (register, login, me)
- `/api/episodes/*` - Episode CRUD + webhook triggers
- `/api/settings` - Webhook configuration
- `/api/production-update` - n8n callback endpoint
- `/api/activity-logs` - Activity history
- `/api/stats` - Dashboard statistics

### Frontend (React + TailwindCSS)
- Dark premium SaaS aesthetic (#0B0B0F background)
- Electric blue primary (#2E5CFF)
- Neon pink secondary (#D946EF)
- Responsive design with sidebar navigation
- Glassmorphism effects on header

## What's Been Implemented (Feb 19, 2026)

### Backend
- ✅ JWT authentication with bcrypt password hashing
- ✅ Episode CRUD with all status states (draft, script_ready, producing, completed, uploaded, failed)
- ✅ Settings API for webhook configuration
- ✅ Production update callback with webhook secret validation
- ✅ Activity logging system
- ✅ Dashboard statistics API
- ✅ **FULL PRODUCTION PIPELINE**:
  - Script generation with GPT-4o (fact-based, scene-structured)
  - Voice synthesis with ElevenLabs (French, deep storytelling)
  - Image generation with DALL-E (cinematic, dark style)
  - Video assembly with FFmpeg (Ken Burns, subtitles, music)
  - YouTube metadata generation (SEO-optimized)

### Frontend
- ✅ Login/Register pages with French UI
- ✅ Dashboard with bento-grid metrics layout
- ✅ Episodes list with search, filter, status badges
- ✅ Create episode form with category/tone selectors
- ✅ Episode detail page with edit dialog
- ✅ **Production Panel** with real-time progress tracking
- ✅ Settings page with webhook configuration
- ✅ History page with activity timeline
- ✅ Responsive sidebar navigation
- ✅ Toast notifications (sonner)

### Design
- ✅ Dark premium aesthetic implemented
- ✅ Custom color scheme with CSS variables
- ✅ Status badges with colored indicators
- ✅ Hover animations and transitions
- ✅ Glassmorphism header effects

## Prioritized Backlog

### P0 (Critical - Next Sprint)
- [ ] Actual webhook HTTP calls to n8n (currently simulated)
- [ ] Rate limiting on production-update endpoint

### P1 (High Priority)
- [ ] Script preview/editor within episodes
- [ ] Batch episode operations
- [ ] Export activity logs

### P2 (Medium Priority)
- [ ] Dashboard charts with Recharts
- [ ] Dark/Light theme toggle
- [ ] Email notifications for status changes
- [ ] API key management for future integrations (ElevenLabs, OpenAI)

### P3 (Low Priority)
- [ ] Multi-language support
- [ ] Team collaboration features
- [ ] Advanced analytics

## Technical Notes

### n8n Webhook Integration (REAL HTTP REQUESTS)
The generate-script and launch-production endpoints now make real HTTP POST requests to the configured webhook URL:

**Payload format:**
```json
{
  "episode_id": "uuid",
  "action": "generate_script" | "launch_production",
  "title": "Episode title",
  "description": "Episode description",
  "category": "Category",
  "tone": "Tone",
  "duration": "12-15 min",
  "format": "Long"
}
```

**Headers sent:**
- `Content-Type: application/json`
- `X-Webhook-Secret: <configured_secret>` (if secret is set)

**Error handling:**
- If webhook fails (timeout, HTTP error, connection error), episode status is set to "failed"
- Error details are logged in activity feed (e.g., "webhook_error: Episode Title - HTTP 404")

### Production Update Callback
External n8n workflows can call `POST /api/production-update` with:
```json
{
  "episode_id": "uuid",
  "status": "completed|uploaded|failed",
  "youtube_url": "optional"
}
```
Header `X-Webhook-Secret` must match configured secret if set.

## Next Tasks
1. Implement actual HTTP POST to n8n webhook
2. Add rate limiting middleware
3. Script content storage and preview
