import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { episodesAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '../components/ui/dialog';
import StatusBadge from '../components/StatusBadge';
import ProductionPanel from '../components/ProductionPanel';
import {
  ArrowLeft,
  Calendar,
  Clock,
  Film,
  Play,
  FileText,
  ExternalLink,
  Pencil,
  Trash2,
  Loader2,
  Sparkles,
  Rocket,
  Youtube,
  Eye,
  Save,
  RefreshCw,
  CheckCircle,
  Euro,
} from 'lucide-react';
import { toast } from 'sonner';

const EpisodeDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [episode, setEpisode] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [editDialogOpen, setEditDialogOpen] = useState(false);
  const [editForm, setEditForm] = useState({});

  // Script preview state
  const [scriptContent, setScriptContent] = useState('');
  const [scriptLoading, setScriptLoading] = useState(false);
  const [scriptSaving, setScriptSaving] = useState(false);
  const [scriptEdited, setScriptEdited] = useState(false);

  // Cost estimate state
  const [costEstimate, setCostEstimate] = useState(null);
  const [costLoading, setCostLoading] = useState(false);

  const fetchEpisode = useCallback(async () => {
    try {
      const response = await episodesAPI.getOne(id);
      setEpisode(response.data);
      setEditForm(response.data);
    } catch (error) {
      toast.error("Épisode non trouvé");
      navigate('/episodes');
    } finally {
      setLoading(false);
    }
  }, [id, navigate]);

  useEffect(() => {
    fetchEpisode();
  }, [fetchEpisode]);

  // Load script when episode has one
  useEffect(() => {
    if (episode?.status === 'script_ready' || episode?.status === 'completed') {
      loadScript();
    }
  }, [episode?.id, episode?.status]);

  const loadScript = async () => {
    try {
      const response = await episodesAPI.getScript(id);
      if (response.data.script) {
        setScriptContent(response.data.script);
        setScriptEdited(false);
        fetchCostEstimate();
      }
    } catch (error) {
      console.error('Failed to load script:', error);
    }
  };

  const fetchCostEstimate = async () => {
    setCostLoading(true);
    try {
      const response = await episodesAPI.getCostEstimate(id);
      setCostEstimate(response.data);
    } catch (error) {
      console.error('Failed to fetch cost estimate:', error);
    } finally {
      setCostLoading(false);
    }
  };

  const handleGenerateScript = async () => {
    setScriptLoading(true);
    try {
      const response = await episodesAPI.generateScriptPreview(id);
      setScriptContent(response.data.script);
      setScriptEdited(false);
      toast.success('Script généré ! Relisez-le et lancez la production.');
      fetchEpisode();
      // Fetch cost after script generation
      setTimeout(fetchCostEstimate, 500);
    } catch (error) {
      const message = error.response?.data?.detail || 'Erreur lors de la génération';
      toast.error(message);
    } finally {
      setScriptLoading(false);
    }
  };

  const handleSaveScript = async () => {
    setScriptSaving(true);
    try {
      await episodesAPI.updateScript(id, scriptContent);
      setScriptEdited(false);
      toast.success('Script sauvegardé');
      fetchCostEstimate();
    } catch (error) {
      toast.error('Erreur lors de la sauvegarde du script');
    } finally {
      setScriptSaving(false);
    }
  };

  const handleLaunchProductionFromScript = async () => {
    // Save script first if edited
    if (scriptEdited) {
      setScriptSaving(true);
      try {
        await episodesAPI.updateScript(id, scriptContent);
        setScriptEdited(false);
      } catch (error) {
        toast.error('Erreur lors de la sauvegarde du script');
        setScriptSaving(false);
        return;
      }
      setScriptSaving(false);
    }

    // Now start full production (will use the saved script)
    setActionLoading(true);
    try {
      await episodesAPI.startFullProduction(id);
      toast.success('Production lancée avec votre script !');
      fetchEpisode();
    } catch (error) {
      const message = error.response?.data?.detail || 'Erreur lors du lancement';
      toast.error(message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleUpdate = async () => {
    setActionLoading(true);
    try {
      await episodesAPI.update(id, editForm);
      toast.success('Épisode mis à jour');
      setEditDialogOpen(false);
      fetchEpisode();
    } catch (error) {
      toast.error('Erreur lors de la mise à jour');
    } finally {
      setActionLoading(false);
    }
  };

  const handleDelete = async () => {
    if (!window.confirm(`Supprimer l'épisode "${episode.title}" ?`)) return;
    try {
      await episodesAPI.delete(id);
      toast.success('Épisode supprimé');
      navigate('/episodes');
    } catch (error) {
      toast.error('Erreur lors de la suppression');
    }
  };

  const formatDate = (dateString) => {
    return new Intl.DateTimeFormat('fr-FR', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    }).format(new Date(dateString));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-8 h-8 border-2 border-nebrya-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!episode) return null;

  const showScriptPanel = episode.status === 'draft' || episode.status === 'script_ready';
  const hasScript = scriptContent && scriptContent.trim().length > 0;

  return (
    <div className="space-y-8" data-testid="episode-detail-page">
      {/* Back button */}
      <div className="flex flex-col sm:flex-row sm:items-center gap-4">
        <Button
          variant="ghost"
          onClick={() => navigate('/episodes')}
          className="btn-ghost w-fit"
          data-testid="back-btn"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          Retour
        </Button>
      </div>

      {/* Episode header */}
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-6">
        <div className="space-y-3">
          <div className="flex items-center gap-3">
            <StatusBadge status={episode.status} size="lg" />
            <span className="text-sm text-nebrya-text-muted">
              ID: {episode.id.slice(0, 8)}...
            </span>
          </div>
          <h1 className="text-3xl lg:text-4xl font-heading font-black text-white">
            {episode.title}
          </h1>
          <p className="text-lg text-nebrya-text-secondary max-w-2xl">
            {episode.description}
          </p>
        </div>

        {/* Actions */}
        <div className="flex flex-wrap gap-3">
          {episode.youtube_url && (
            <a href={episode.youtube_url} target="_blank" rel="noopener noreferrer">
              <Button className="bg-red-600 hover:bg-red-700 text-white">
                <Youtube className="w-4 h-4 mr-2" />
                Voir sur YouTube
              </Button>
            </a>
          )}
          <Button
            variant="outline"
            onClick={() => setEditDialogOpen(true)}
            className="btn-secondary"
            data-testid="edit-episode-btn"
          >
            <Pencil className="w-4 h-4 mr-2" />
            Modifier
          </Button>
          <Button
            variant="outline"
            onClick={handleDelete}
            className="border-nebrya-error text-nebrya-error hover:bg-nebrya-error hover:text-white"
            data-testid="delete-episode-btn"
          >
            <Trash2 className="w-4 h-4 mr-2" />
            Supprimer
          </Button>
        </div>
      </div>

      {/* Details grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2 nebrya-card">
          <CardHeader className="border-b border-nebrya-border">
            <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
              <Film className="w-5 h-5 text-nebrya-primary" />
              Informations de l'épisode
            </CardTitle>
          </CardHeader>
          <CardContent className="p-6">
            <dl className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              <div>
                <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">Catégorie</dt>
                <dd className="mt-1 text-white">{episode.category}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">Ton</dt>
                <dd className="mt-1 text-white">{episode.tone}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">Durée cible</dt>
                <dd className="mt-1 text-white flex items-center gap-2">
                  <Clock className="w-4 h-4 text-nebrya-text-muted" />
                  {episode.duration}
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">Format</dt>
                <dd className="mt-1 text-white">{episode.format}</dd>
              </div>
              {episode.youtube_url && (
                <div className="sm:col-span-2">
                  <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">URL YouTube</dt>
                  <dd className="mt-1">
                    <a href={episode.youtube_url} target="_blank" rel="noopener noreferrer"
                      className="text-nebrya-primary hover:text-nebrya-primary-hover flex items-center gap-2">
                      {episode.youtube_url}
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  </dd>
                </div>
              )}
            </dl>
          </CardContent>
        </Card>

        <Card className="nebrya-card">
          <CardHeader className="border-b border-nebrya-border">
            <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
              <Calendar className="w-5 h-5 text-nebrya-secondary" />
              Chronologie
            </CardTitle>
          </CardHeader>
          <CardContent className="p-6 space-y-6">
            <div>
              <p className="text-sm text-nebrya-text-muted">Créé le</p>
              <p className="text-white mt-1">{formatDate(episode.created_at)}</p>
            </div>
            <div>
              <p className="text-sm text-nebrya-text-muted">Dernière modification</p>
              <p className="text-white mt-1">{formatDate(episode.updated_at)}</p>
            </div>
            <div>
              <p className="text-sm text-nebrya-text-muted">Statut actuel</p>
              <div className="mt-2">
                <StatusBadge status={episode.status} />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Script Preview/Edit Panel */}
      {showScriptPanel && (
        <Card className="nebrya-card overflow-hidden" data-testid="script-panel">
          <CardHeader className="border-b border-nebrya-border">
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
                <FileText className="w-5 h-5 text-nebrya-info" />
                Script de l'épisode
              </CardTitle>
              <div className="flex items-center gap-2">
                {hasScript && scriptEdited && (
                  <span className="text-xs text-amber-400 flex items-center gap-1">
                    <Pencil className="w-3 h-3" /> Modifié (non sauvegardé)
                  </span>
                )}
                {hasScript && !scriptEdited && (
                  <span className="text-xs text-emerald-400 flex items-center gap-1">
                    <CheckCircle className="w-3 h-3" /> Prêt
                  </span>
                )}
              </div>
            </div>
          </CardHeader>
          <CardContent className="p-6 space-y-4">
            {!hasScript ? (
              /* No script yet - show generate button */
              <div className="text-center py-8 space-y-4">
                <div className="w-16 h-16 mx-auto rounded-full bg-nebrya-primary/10 flex items-center justify-center">
                  <Sparkles className="w-8 h-8 text-nebrya-primary" />
                </div>
                <div>
                  <p className="text-white font-medium">Aucun script généré</p>
                  <p className="text-sm text-nebrya-text-muted mt-1">
                    Générez le script avec GPT-4o, relisez-le et modifiez-le avant de lancer la production vidéo.
                  </p>
                </div>
                <Button
                  onClick={handleGenerateScript}
                  disabled={scriptLoading || !episode.description}
                  className="btn-primary"
                  data-testid="generate-script-preview-btn"
                >
                  {scriptLoading ? (
                    <>
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      Génération en cours...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4 mr-2" />
                      Générer le script
                    </>
                  )}
                </Button>
                {!episode.description && (
                  <p className="text-xs text-amber-400">
                    Ajoutez une description détaillée pour générer le script
                  </p>
                )}
              </div>
            ) : (
              /* Script exists - show editor */
              <>
                <div className="relative">
                  <Textarea
                    value={scriptContent}
                    onChange={(e) => {
                      setScriptContent(e.target.value);
                      setScriptEdited(true);
                    }}
                    className="nebrya-input min-h-[400px] font-mono text-sm leading-relaxed resize-y"
                    placeholder="Le script apparaîtra ici..."
                    data-testid="script-editor"
                  />
                  <div className="absolute bottom-3 right-3 text-xs text-nebrya-text-muted">
                    {scriptContent.split(/\s+/).filter(Boolean).length} mots
                  </div>
                </div>

                {/* Actions */}
                <div className="flex flex-wrap items-center gap-3">
                  <Button
                    onClick={handleGenerateScript}
                    disabled={scriptLoading}
                    variant="outline"
                    className="btn-secondary"
                    data-testid="regenerate-script-btn"
                  >
                    {scriptLoading ? (
                      <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    ) : (
                      <RefreshCw className="w-4 h-4 mr-2" />
                    )}
                    Régénérer
                  </Button>

                  {scriptEdited && (
                    <Button
                      onClick={handleSaveScript}
                      disabled={scriptSaving}
                      variant="outline"
                      className="btn-secondary"
                      data-testid="save-script-btn"
                    >
                      {scriptSaving ? (
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                      ) : (
                        <Save className="w-4 h-4 mr-2" />
                      )}
                      Sauvegarder
                    </Button>
                  )}

                  <div className="flex-1" />

                  <Button
                    onClick={handleLaunchProductionFromScript}
                    disabled={actionLoading || scriptSaving}
                    className="btn-primary"
                    data-testid="launch-production-from-script-btn"
                  >
                    {actionLoading ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Lancement...
                      </>
                    ) : (
                      <>
                        <Rocket className="w-4 h-4 mr-2" />
                        Valider et lancer la production
                      </>
                    )}
                  </Button>
                </div>

                {/* Cost Estimate */}
                {costLoading && (
                  <div className="flex items-center gap-2 p-4 rounded-lg bg-nebrya-bg-tertiary">
                    <Loader2 className="w-4 h-4 animate-spin text-nebrya-primary" />
                    <span className="text-sm text-nebrya-text-secondary">Calcul de l'estimation...</span>
                  </div>
                )}
                {costEstimate?.has_estimate && !costLoading && (
                  <div className="p-4 rounded-lg border border-nebrya-border bg-nebrya-bg-tertiary space-y-3" data-testid="cost-estimate-panel">
                    <div className="flex items-center justify-between">
                      <h4 className="text-sm font-semibold text-white flex items-center gap-2">
                        <Euro className="w-4 h-4 text-emerald-400" />
                        Coût estimé de la production
                      </h4>
                      <span className="text-lg font-bold text-emerald-400" data-testid="cost-total">
                        ~{costEstimate.total_cost.toFixed(2)} €
                      </span>
                    </div>

                    <div className="space-y-2">
                      {costEstimate.breakdown.map((item, i) => (
                        <div key={i} className="flex items-center justify-between text-sm" data-testid={`cost-row-${i}`}>
                          <div className="flex items-center gap-2 min-w-0">
                            <span className="text-nebrya-text-secondary">{item.service}</span>
                            <span className="text-xs text-nebrya-text-muted">({item.detail})</span>
                            {item.already_paid && (
                              <span className="text-[10px] px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-400 whitespace-nowrap">déjà payé</span>
                            )}
                          </div>
                          <span className="text-white font-medium tabular-nums ml-2">{item.cost.toFixed(3)} €</span>
                        </div>
                      ))}
                    </div>

                    {costEstimate.metrics && (
                      <div className="flex flex-wrap gap-3 pt-2 border-t border-nebrya-border text-xs text-nebrya-text-muted">
                        <span>{costEstimate.metrics.word_count.toLocaleString()} mots</span>
                        <span>{costEstimate.metrics.tts_chars.toLocaleString()} car. narration</span>
                        <span>{costEstimate.metrics.scene_count} scènes</span>
                        <span>~{costEstimate.metrics.estimated_duration_min} min</span>
                      </div>
                    )}

                    <p className="text-[10px] text-nebrya-text-muted italic">
                      Estimation indicative basée sur les tarifs configurés dans les paramètres. Le coût réel peut varier.
                    </p>
                  </div>
                )}

                <div className="p-3 rounded-lg bg-nebrya-bg-tertiary">
                  <p className="text-xs text-nebrya-text-muted">
                    Relisez et modifiez le script ci-dessus. La production utilisera exactement ce texte pour la narration vocale, les images et les sous-titres.
                    Chaque bloc <code className="text-nebrya-primary">[SCENE X: ...]</code> deviendra une scène de la vidéo.
                  </p>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      )}

      {/* Production Panel */}
      <ProductionPanel episode={episode} onUpdate={fetchEpisode} />

      {/* Edit Dialog */}
      <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
        <DialogContent className="bg-nebrya-bg-secondary border-nebrya-border max-w-2xl">
          <DialogHeader>
            <DialogTitle className="text-xl font-heading font-bold text-white">
              Modifier l'épisode
            </DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="form-group">
              <Label className="form-label">Titre</Label>
              <Input
                value={editForm.title || ''}
                onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
                className="nebrya-input"
                data-testid="edit-title-input"
              />
            </div>
            <div className="form-group">
              <Label className="form-label">Description</Label>
              <Textarea
                value={editForm.description || ''}
                onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
                className="nebrya-input min-h-[100px]"
                data-testid="edit-description-input"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="form-group">
                <Label className="form-label">Catégorie</Label>
                <Input
                  value={editForm.category || ''}
                  onChange={(e) => setEditForm({ ...editForm, category: e.target.value })}
                  className="nebrya-input"
                />
              </div>
              <div className="form-group">
                <Label className="form-label">Ton</Label>
                <Input
                  value={editForm.tone || ''}
                  onChange={(e) => setEditForm({ ...editForm, tone: e.target.value })}
                  className="nebrya-input"
                />
              </div>
            </div>
            <div className="form-group">
              <Label className="form-label">Statut</Label>
              <Select
                value={editForm.status}
                onValueChange={(value) => setEditForm({ ...editForm, status: value })}
              >
                <SelectTrigger className="nebrya-input" data-testid="edit-status-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className="bg-nebrya-bg-secondary border-nebrya-border">
                  <SelectItem value="draft">Brouillon</SelectItem>
                  <SelectItem value="script_ready">Script prêt</SelectItem>
                  <SelectItem value="producing">En production</SelectItem>
                  <SelectItem value="completed">Terminé</SelectItem>
                  <SelectItem value="uploaded">Publié</SelectItem>
                  <SelectItem value="failed">Échoué</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="form-group">
              <Label className="form-label">URL YouTube</Label>
              <Input
                value={editForm.youtube_url || ''}
                onChange={(e) => setEditForm({ ...editForm, youtube_url: e.target.value })}
                placeholder="https://youtube.com/watch?v=..."
                className="nebrya-input"
                data-testid="edit-youtube-url-input"
              />
            </div>
          </div>
          <DialogFooter>
            <Button
              variant="outline"
              onClick={() => setEditDialogOpen(false)}
              className="btn-secondary"
            >
              Annuler
            </Button>
            <Button
              onClick={handleUpdate}
              disabled={actionLoading}
              className="btn-primary"
              data-testid="save-edit-btn"
            >
              {actionLoading ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : null}
              Enregistrer
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default EpisodeDetail;
