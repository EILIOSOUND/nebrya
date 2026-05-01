import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import {
  Loader2,
  Play,
  CheckCircle,
  XCircle,
  Download,
  Mic,
  Image,
  Video,
  Music,
  FileText,
  Youtube,
  Rocket,
  Clock,
  Sparkles,
} from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '../lib/utils';

const API_BASE = process.env.REACT_APP_BACKEND_URL;

// Pipeline steps definition
const PIPELINE_STEPS = [
  { id: 'script',    label: 'Script',       icon: FileText, range: [0, 15] },
  { id: 'voice',     label: 'Narration',    icon: Mic,      range: [15, 50] },
  { id: 'images',    label: 'Images',       icon: Image,    range: [50, 75] },
  { id: 'assembly',  label: 'Assemblage',   icon: Video,    range: [75, 92] },
  { id: 'music',     label: 'Musique',      icon: Music,    range: [92, 96] },
  { id: 'intro',     label: 'Intro',        icon: Sparkles, range: [96, 98] },
  { id: 'metadata',  label: 'YouTube SEO',  icon: Youtube,  range: [98, 100] },
];

function detectActiveStep(progress, currentStep) {
  const step = currentStep?.toLowerCase() || '';
  if (step.includes('script') || step.includes('scénarisation'))  return 'script';
  if (step.includes('voix') || step.includes('narration'))        return 'voice';
  if (step.includes('image'))                                     return 'images';
  if (step.includes('musique') || step.includes('ambiance'))      return 'music';
  if (step.includes('intro'))                                     return 'intro';
  if (step.includes('youtube') || step.includes('métadonnées'))   return 'metadata';
  if (step.includes('vidéo') || step.includes('scène') || step.includes('assembl') || step.includes('fusion'))
    return 'assembly';

  // Fallback: deduce from progress %
  for (const s of PIPELINE_STEPS) {
    if (progress >= s.range[0] && progress < s.range[1]) return s.id;
  }
  return PIPELINE_STEPS[0].id;
}

function getStepStatus(stepDef, activeStepId, progress) {
  const activeIdx = PIPELINE_STEPS.findIndex(s => s.id === activeStepId);
  const thisIdx   = PIPELINE_STEPS.findIndex(s => s.id === stepDef.id);
  if (thisIdx < activeIdx)  return 'done';
  if (thisIdx === activeIdx) return 'active';
  return 'pending';
}

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, '0')}`;
}

const ProductionPanel = ({ episode, onUpdate }) => {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [polling, setPolling] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const startTimeRef = useRef(null);
  const [smoothProgress, setSmoothProgress] = useState(0);

  const fetchStatus = useCallback(async () => {
    try {
      const token = localStorage.getItem('nebrya_token');
      const response = await fetch(
        `${API_BASE}/api/episodes/${episode.id}/production-status`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      const data = await response.json();
      setStatus(data);

      if (data.status === 'running' && !startTimeRef.current) {
        startTimeRef.current = Date.now();
      }

      if (data.status === 'completed' || data.status === 'failed') {
        setPolling(false);
        startTimeRef.current = null;
        if (onUpdate) onUpdate();
      }
    } catch (error) {
      console.error('Status fetch error:', error);
    }
  }, [episode.id, onUpdate]);

  // Initial fetch
  useEffect(() => { fetchStatus(); }, [fetchStatus]);

  // Polling every 2s when running
  useEffect(() => {
    let interval;
    if (polling) interval = setInterval(fetchStatus, 2000);
    return () => clearInterval(interval);
  }, [polling, fetchStatus]);

  // Auto-start polling if episode is in producing state
  useEffect(() => {
    if (episode.status === 'producing' || status?.status === 'running') {
      setPolling(true);
      if (!startTimeRef.current) startTimeRef.current = Date.now();
    }
  }, [episode.status, status?.status]);

  // Elapsed timer
  useEffect(() => {
    let timer;
    if (polling || status?.status === 'running') {
      timer = setInterval(() => {
        if (startTimeRef.current) {
          setElapsed(Math.floor((Date.now() - startTimeRef.current) / 1000));
        }
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [polling, status?.status]);

  // Smooth progress animation
  useEffect(() => {
    const target = status?.progress || 0;
    const step = () => {
      setSmoothProgress(prev => {
        if (prev < target) return Math.min(prev + 0.5, target);
        return target;
      });
    };
    const anim = setInterval(step, 30);
    return () => clearInterval(anim);
  }, [status?.progress]);

  const startProduction = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem('nebrya_token');
      const response = await fetch(
        `${API_BASE}/api/episodes/${episode.id}/start-full-production`,
        { method: 'POST', headers: { Authorization: `Bearer ${token}` } }
      );
      if (response.ok) {
        toast.success('Production lancee !');
        startTimeRef.current = Date.now();
        setElapsed(0);
        setPolling(true);
        fetchStatus();
      } else {
        const error = await response.json();
        toast.error(error.detail || 'Erreur lors du lancement');
      }
    } catch (error) {
      toast.error('Erreur de connexion');
    } finally {
      setLoading(false);
    }
  };

  const downloadVideo = async () => {
    const token = localStorage.getItem('nebrya_token');
    const url = `${API_BASE}/api/episodes/${episode.id}/download-video?token=${encodeURIComponent(token)}`;
    toast.info('Telechargement en cours...');
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error('Erreur telechargement');
      const blob = await response.blob();
      const blobUrl = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = blobUrl;
      a.download = `${episode.title.slice(0, 30).replace(/[^a-zA-Z0-9\u00C0-\u024F ]/g, '_')}.mp4`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(blobUrl);
      toast.success('Video telechargee !');
    } catch (error) {
      console.error('Download error:', error);
      toast.error('Erreur lors du telechargement');
    }
  };

  const isRunning   = status?.status === 'running';
  const isCompleted = status?.status === 'completed';
  const isFailed    = status?.status === 'failed';
  const isProducing = episode.status === 'producing';
  const activeStepId = isRunning ? detectActiveStep(status.progress, status.current_step) : null;

  return (
    <Card className="nebrya-card overflow-hidden" data-testid="production-panel">
      <CardHeader className="border-b border-nebrya-border">
        <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
          <Rocket className="w-5 h-5 text-nebrya-secondary" />
          Production Automatique
        </CardTitle>
      </CardHeader>
      <CardContent className="p-6 space-y-5">

        {/* ===== RUNNING STATE ===== */}
        {(isRunning || isProducing) && (
          <>
            {/* Header with elapsed time */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="relative">
                  <div className="w-2.5 h-2.5 rounded-full bg-nebrya-primary animate-pulse" />
                  <div className="absolute inset-0 w-2.5 h-2.5 rounded-full bg-nebrya-primary animate-ping opacity-40" />
                </div>
                <span className="text-sm font-medium text-white">Production en cours</span>
              </div>
              <div className="flex items-center gap-1.5 text-xs text-nebrya-text-muted" data-testid="elapsed-timer">
                <Clock className="w-3.5 h-3.5" />
                <span>{formatTime(elapsed)}</span>
              </div>
            </div>

            {/* Progress bar */}
            <div className="space-y-1.5">
              <div className="flex items-center justify-between text-xs">
                <span className="text-nebrya-text-secondary font-medium">
                  {status?.current_step || 'Initialisation...'}
                </span>
                <span className="text-nebrya-primary font-bold tabular-nums">
                  {Math.round(smoothProgress)}%
                </span>
              </div>
              <div className="h-2.5 w-full rounded-full bg-nebrya-bg-tertiary overflow-hidden" data-testid="progress-bar">
                <div
                  className="h-full rounded-full transition-all duration-300 ease-out relative"
                  style={{
                    width: `${smoothProgress}%`,
                    background: 'linear-gradient(90deg, #2E5CFF 0%, #7C3AED 50%, #D946EF 100%)',
                  }}
                >
                  <div
                    className="absolute inset-0 rounded-full opacity-40"
                    style={{
                      background: 'linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.3) 50%, transparent 100%)',
                      animation: 'shimmer 2s infinite',
                    }}
                  />
                </div>
              </div>
            </div>

            {/* Pipeline steps */}
            <div className="grid grid-cols-7 gap-1" data-testid="pipeline-steps">
              {PIPELINE_STEPS.map((step) => {
                const stepStatus = activeStepId ? getStepStatus(step, activeStepId, status?.progress || 0) : 'pending';
                const Icon = step.icon;
                return (
                  <div
                    key={step.id}
                    className={cn(
                      'flex flex-col items-center gap-1.5 py-2 px-1 rounded-lg transition-all duration-300',
                      stepStatus === 'active'  && 'bg-nebrya-primary/15',
                      stepStatus === 'done'    && 'opacity-60',
                    )}
                    data-testid={`step-${step.id}`}
                  >
                    <div
                      className={cn(
                        'w-8 h-8 rounded-full flex items-center justify-center transition-all duration-300',
                        stepStatus === 'pending' && 'bg-nebrya-bg-tertiary text-nebrya-text-muted',
                        stepStatus === 'active'  && 'bg-nebrya-primary/20 text-nebrya-primary ring-2 ring-nebrya-primary/40',
                        stepStatus === 'done'    && 'bg-emerald-500/20 text-emerald-400',
                      )}
                    >
                      {stepStatus === 'done' ? (
                        <CheckCircle className="w-4 h-4" />
                      ) : stepStatus === 'active' ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : (
                        <Icon className="w-4 h-4" />
                      )}
                    </div>
                    <span
                      className={cn(
                        'text-[10px] leading-tight text-center font-medium',
                        stepStatus === 'active'  && 'text-nebrya-primary',
                        stepStatus === 'done'    && 'text-emerald-400',
                        stepStatus === 'pending' && 'text-nebrya-text-muted',
                      )}
                    >
                      {step.label}
                    </span>
                  </div>
                );
              })}
            </div>
          </>
        )}

        {/* ===== COMPLETED STATE ===== */}
        {isCompleted && (
          <div className="space-y-4">
            <div className="flex items-center gap-3 p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/30">
              <CheckCircle className="w-6 h-6 text-emerald-400 shrink-0" />
              <div>
                <p className="text-white font-medium">Production terminee !</p>
                <p className="text-xs text-nebrya-text-muted">Votre video est prete</p>
              </div>
            </div>

            {status.youtube_metadata && (
              <div className="p-4 rounded-lg bg-nebrya-bg-tertiary space-y-3">
                <h4 className="text-sm font-medium text-white flex items-center gap-2">
                  <Youtube className="w-4 h-4 text-red-500" />
                  Metadonnees YouTube
                </h4>
                <div className="space-y-2">
                  <div>
                    <p className="text-xs text-nebrya-text-muted">Titre</p>
                    <p className="text-sm text-white">{status.youtube_metadata.title}</p>
                  </div>
                  {status.youtube_metadata.tags?.length > 0 && (
                    <div>
                      <p className="text-xs text-nebrya-text-muted">Tags</p>
                      <div className="flex flex-wrap gap-1 mt-1">
                        {status.youtube_metadata.tags.slice(0, 8).map((tag, i) => (
                          <span key={i} className="px-2 py-0.5 text-xs rounded bg-nebrya-border text-nebrya-text-secondary">
                            {tag}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ===== FAILED STATE ===== */}
        {isFailed && (
          <div className="flex items-center gap-3 p-4 rounded-lg bg-red-500/10 border border-red-500/30">
            <XCircle className="w-6 h-6 text-red-400 shrink-0" />
            <div className="min-w-0">
              <p className="text-white font-medium">Erreur de production</p>
              <p className="text-xs text-red-400 truncate">{status.error}</p>
            </div>
          </div>
        )}

        {/* ===== ACTION BUTTONS ===== */}
        <div className="flex flex-wrap gap-3">
          {!isRunning && !isProducing && !isCompleted && (
            <Button
              onClick={startProduction}
              disabled={loading || !episode.description}
              className="btn-primary flex-1"
              data-testid="start-production-btn"
            >
              {loading ? (
                <><Loader2 className="w-4 h-4 mr-2 animate-spin" />Lancement...</>
              ) : (
                <><Rocket className="w-4 h-4 mr-2" />Lancer la production</>
              )}
            </Button>
          )}

          {isCompleted && (
            <Button onClick={downloadVideo} className="btn-primary flex-1" data-testid="download-video-btn">
              <Download className="w-4 h-4 mr-2" />
              Telecharger la video
            </Button>
          )}

          {isFailed && (
            <Button
              onClick={startProduction}
              disabled={loading}
              className="bg-nebrya-error hover:bg-nebrya-error/80 text-white flex-1"
              data-testid="retry-production-btn"
            >
              <Play className="w-4 h-4 mr-2" />
              Reessayer
            </Button>
          )}
        </div>

        {/* ===== PIPELINE INFO (idle state) ===== */}
        {!isRunning && !isProducing && !isCompleted && (
          <div className="p-4 rounded-lg bg-nebrya-bg-tertiary">
            <h4 className="text-sm font-medium text-white mb-3">
              Pipeline de generation automatique :
            </h4>
            <div className="grid grid-cols-2 gap-2 text-xs">
              {[
                { icon: FileText, text: 'Script GPT-4o' },
                { icon: Mic,      text: 'Narration ElevenLabs' },
                { icon: Image,    text: 'Images DALL-E' },
                { icon: Video,    text: 'Ken Burns + sous-titres' },
                { icon: Music,    text: "Musique d'ambiance" },
                { icon: Youtube,  text: 'Metadonnees SEO' },
              ].map((item, i) => (
                <div key={i} className="flex items-center gap-2 text-nebrya-text-secondary">
                  <item.icon className="w-3.5 h-3.5" />
                  <span>{item.text}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {!episode.description && (
          <p className="text-xs text-amber-400">
            Ajoutez une description detaillee pour lancer la production
          </p>
        )}
      </CardContent>

      {/* Shimmer animation */}
      <style>{`
        @keyframes shimmer {
          0% { transform: translateX(-100%); }
          100% { transform: translateX(200%); }
        }
      `}</style>
    </Card>
  );
};

export default ProductionPanel;
