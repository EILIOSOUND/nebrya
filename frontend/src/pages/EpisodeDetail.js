import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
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

  useEffect(() => {
    fetchEpisode();
  }, [id]);

  const fetchEpisode = async () => {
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
  };

  const handleGenerateScript = async () => {
    setActionLoading(true);
    try {
      await episodesAPI.generateScript(id);
      toast.success('Génération du script lancée');
      fetchEpisode();
    } catch (error) {
      const message = error.response?.data?.detail || 'Erreur lors de la génération';
      toast.error(message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleLaunchProduction = async () => {
    setActionLoading(true);
    try {
      await episodesAPI.launchProduction(id);
      toast.success('Production lancée');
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

  return (
    <div className="space-y-8" data-testid="episode-detail-page">
      {/* Back button and header */}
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
          {episode.status === 'draft' && (
            <>
              <Button
                onClick={handleGenerateScript}
                disabled={actionLoading}
                className="bg-nebrya-info hover:bg-nebrya-info/80 text-white"
                data-testid="generate-script-btn"
              >
                {actionLoading ? (
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Sparkles className="w-4 h-4 mr-2" />
                )}
                Générer le script
              </Button>
              <Button
                onClick={handleLaunchProduction}
                disabled={actionLoading}
                className="btn-primary"
                data-testid="launch-production-btn"
              >
                {actionLoading ? (
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Rocket className="w-4 h-4 mr-2" />
                )}
                Lancer production
              </Button>
            </>
          )}
          {episode.status === 'script_ready' && (
            <Button
              onClick={handleLaunchProduction}
              disabled={actionLoading}
              className="btn-primary"
              data-testid="launch-production-btn"
            >
              {actionLoading ? (
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              ) : (
                <Rocket className="w-4 h-4 mr-2" />
              )}
              Lancer production
            </Button>
          )}
          {episode.youtube_url && (
            <a
              href={episode.youtube_url}
              target="_blank"
              rel="noopener noreferrer"
            >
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
        {/* Main info */}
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
                <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">
                  Catégorie
                </dt>
                <dd className="mt-1 text-white">{episode.category}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">
                  Ton
                </dt>
                <dd className="mt-1 text-white">{episode.tone}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">
                  Durée cible
                </dt>
                <dd className="mt-1 text-white flex items-center gap-2">
                  <Clock className="w-4 h-4 text-nebrya-text-muted" />
                  {episode.duration}
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">
                  Format
                </dt>
                <dd className="mt-1 text-white">{episode.format}</dd>
              </div>
              {episode.youtube_url && (
                <div className="sm:col-span-2">
                  <dt className="text-sm font-medium text-nebrya-text-muted uppercase tracking-wider">
                    URL YouTube
                  </dt>
                  <dd className="mt-1">
                    <a
                      href={episode.youtube_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-nebrya-primary hover:text-nebrya-primary-hover flex items-center gap-2"
                    >
                      {episode.youtube_url}
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  </dd>
                </div>
              )}
            </dl>
          </CardContent>
        </Card>

        {/* Timeline */}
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
              {actionLoading ? (
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              ) : null}
              Enregistrer
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default EpisodeDetail;
