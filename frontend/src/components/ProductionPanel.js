import React, { useState, useEffect, useCallback } from 'react';
import { episodesAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Progress } from '../components/ui/progress';
import {
  Loader2,
  Play,
  CheckCircle,
  XCircle,
  Download,
  Film,
  Mic,
  Image,
  Video,
  Music,
  FileText,
  Youtube,
  Rocket,
} from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '../lib/utils';

const API_BASE = process.env.REACT_APP_BACKEND_URL;

const ProductionPanel = ({ episode, onUpdate }) => {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(false);
  const [polling, setPolling] = useState(false);

  const fetchStatus = useCallback(async () => {
    try {
      const token = localStorage.getItem('nebrya_token');
      const response = await fetch(
        `${API_BASE}/api/episodes/${episode.id}/production-status`,
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      const data = await response.json();
      setStatus(data);

      // Stop polling if completed or failed
      if (data.status === 'completed' || data.status === 'failed') {
        setPolling(false);
        if (onUpdate) onUpdate();
      }
    } catch (error) {
      console.error('Failed to fetch status:', error);
    }
  }, [episode.id, onUpdate]);

  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  useEffect(() => {
    let interval;
    if (polling) {
      interval = setInterval(fetchStatus, 3000);
    }
    return () => clearInterval(interval);
  }, [polling, fetchStatus]);

  const startProduction = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem('nebrya_token');
      const response = await fetch(
        `${API_BASE}/api/episodes/${episode.id}/start-full-production`,
        {
          method: 'POST',
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      if (response.ok) {
        toast.success('Production lancée !');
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
    
    toast.info('Téléchargement en cours...');
    
    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error('Erreur téléchargement');
      
      const blob = await response.blob();
      const blobUrl = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = blobUrl;
      a.download = `${episode.title.slice(0, 30).replace(/[^a-zA-Z0-9àâäéèêëïîôùûüÿçÀÂÄÉÈÊËÏÎÔÙÛÜŸÇ ]/g, '_')}.mp4`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.URL.revokeObjectURL(blobUrl);
      toast.success('Vidéo téléchargée !');
    } catch (error) {
      console.error('Download error:', error);
      toast.error('Erreur lors du téléchargement');
    }
  };

  const getStepIcon = (step) => {
    if (step.includes('script')) return FileText;
    if (step.includes('Voix') || step.includes('narration')) return Mic;
    if (step.includes('Image') || step.includes('image')) return Image;
    if (step.includes('Vidéo') || step.includes('vidéo') || step.includes('scène')) return Video;
    if (step.includes('musique')) return Music;
    if (step.includes('YouTube')) return Youtube;
    return Film;
  };

  const isRunning = status?.status === 'running';
  const isCompleted = status?.status === 'completed';
  const isFailed = status?.status === 'failed';

  return (
    <Card className="nebrya-card">
      <CardHeader className="border-b border-nebrya-border">
        <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
          <Rocket className="w-5 h-5 text-nebrya-secondary" />
          Production Automatique
        </CardTitle>
      </CardHeader>
      <CardContent className="p-6 space-y-6">
        {/* Status display */}
        {status && (
          <div className="space-y-4">
            {/* Progress bar */}
            {isRunning && (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-nebrya-text-secondary">Progression</span>
                  <span className="text-nebrya-primary font-medium">
                    {status.progress}%
                  </span>
                </div>
                <Progress value={status.progress} className="h-2" />
              </div>
            )}

            {/* Current step */}
            <div
              className={cn(
                'flex items-center gap-3 p-4 rounded-lg',
                isRunning && 'bg-nebrya-primary/10 border border-nebrya-primary/30',
                isCompleted && 'bg-nebrya-success/10 border border-nebrya-success/30',
                isFailed && 'bg-nebrya-error/10 border border-nebrya-error/30'
              )}
            >
              {isRunning && (
                <>
                  <Loader2 className="w-5 h-5 text-nebrya-primary animate-spin" />
                  <div>
                    <p className="text-white font-medium">{status.current_step}</p>
                    <p className="text-xs text-nebrya-text-muted">Production en cours...</p>
                  </div>
                </>
              )}
              {isCompleted && (
                <>
                  <CheckCircle className="w-5 h-5 text-nebrya-success" />
                  <div>
                    <p className="text-white font-medium">Production terminée !</p>
                    <p className="text-xs text-nebrya-text-muted">
                      Votre vidéo est prête à être téléchargée
                    </p>
                  </div>
                </>
              )}
              {isFailed && (
                <>
                  <XCircle className="w-5 h-5 text-nebrya-error" />
                  <div>
                    <p className="text-white font-medium">Erreur de production</p>
                    <p className="text-xs text-nebrya-error">{status.error}</p>
                  </div>
                </>
              )}
            </div>

            {/* YouTube metadata (when completed) */}
            {isCompleted && status.youtube_metadata && (
              <div className="p-4 rounded-lg bg-nebrya-bg-tertiary space-y-3">
                <h4 className="text-sm font-medium text-white flex items-center gap-2">
                  <Youtube className="w-4 h-4 text-red-500" />
                  Métadonnées YouTube générées
                </h4>
                <div className="space-y-2">
                  <div>
                    <p className="text-xs text-nebrya-text-muted">Titre</p>
                    <p className="text-sm text-white">{status.youtube_metadata.title}</p>
                  </div>
                  <div>
                    <p className="text-xs text-nebrya-text-muted">Tags</p>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {status.youtube_metadata.tags?.slice(0, 8).map((tag, i) => (
                        <span
                          key={i}
                          className="px-2 py-0.5 text-xs rounded bg-nebrya-border text-nebrya-text-secondary"
                        >
                          {tag}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Actions */}
        <div className="flex flex-wrap gap-3">
          {!isRunning && !isCompleted && (
            <Button
              onClick={startProduction}
              disabled={loading || !episode.description}
              className="btn-primary flex-1"
              data-testid="start-production-btn"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                  Lancement...
                </>
              ) : (
                <>
                  <Rocket className="w-4 h-4 mr-2" />
                  Lancer la production complète
                </>
              )}
            </Button>
          )}

          {isCompleted && (
            <Button
              onClick={downloadVideo}
              className="btn-primary flex-1"
              data-testid="download-video-btn"
            >
              <Download className="w-4 h-4 mr-2" />
              Télécharger la vidéo
            </Button>
          )}

          {isFailed && (
            <Button
              onClick={startProduction}
              disabled={loading}
              className="bg-nebrya-error hover:bg-nebrya-error/80 text-white flex-1"
            >
              <Play className="w-4 h-4 mr-2" />
              Réessayer
            </Button>
          )}
        </div>

        {/* Pipeline info */}
        {!isRunning && !isCompleted && (
          <div className="p-4 rounded-lg bg-nebrya-bg-tertiary">
            <h4 className="text-sm font-medium text-white mb-3">
              Ce qui sera généré automatiquement :
            </h4>
            <div className="grid grid-cols-2 gap-2 text-xs">
              {[
                { icon: FileText, text: 'Script avec GPT-4o' },
                { icon: Mic, text: 'Narration ElevenLabs' },
                { icon: Image, text: 'Images DALL-E' },
                { icon: Video, text: 'Ken Burns + sous-titres' },
                { icon: Music, text: "Musique d'ambiance" },
                { icon: Youtube, text: 'Métadonnées SEO' },
              ].map((item, i) => (
                <div key={i} className="flex items-center gap-2 text-nebrya-text-secondary">
                  <item.icon className="w-3.5 h-3.5" />
                  <span>{item.text}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Requirements notice */}
        {!episode.description && (
          <p className="text-xs text-amber-400">
            ⚠️ Ajoutez une description détaillée pour lancer la production
          </p>
        )}
      </CardContent>
    </Card>
  );
};

export default ProductionPanel;
