import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { episodesAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { Card, CardContent } from '../components/ui/card';
import { Input } from '../components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import StatusBadge from '../components/StatusBadge';
import {
  Plus,
  Search,
  Film,
  ArrowRight,
  Calendar,
  ExternalLink,
  MoreVertical,
  Trash2,
  Eye,
  Play,
} from 'lucide-react';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '../components/ui/dropdown-menu';
import { toast } from 'sonner';

const Episodes = () => {
  const [episodes, setEpisodes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  useEffect(() => {
    fetchEpisodes();
  }, []);

  const fetchEpisodes = async () => {
    try {
      const response = await episodesAPI.getAll();
      setEpisodes(response.data);
    } catch (error) {
      toast.error('Erreur lors du chargement des épisodes');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id, title) => {
    if (!window.confirm(`Supprimer l'épisode "${title}" ?`)) return;

    try {
      await episodesAPI.delete(id);
      toast.success('Épisode supprimé');
      fetchEpisodes();
    } catch (error) {
      toast.error('Erreur lors de la suppression');
    }
  };

  const handleLaunchProduction = async (id) => {
    try {
      await episodesAPI.launchProduction(id);
      toast.success('Production lancée');
      fetchEpisodes();
    } catch (error) {
      const message = error.response?.data?.detail || 'Erreur lors du lancement';
      toast.error(message);
    }
  };

  const filteredEpisodes = episodes.filter((ep) => {
    const matchesSearch =
      ep.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      ep.description.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus = statusFilter === 'all' || ep.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const formatDate = (dateString) => {
    return new Intl.DateTimeFormat('fr-FR', {
      day: 'numeric',
      month: 'long',
      year: 'numeric',
    }).format(new Date(dateString));
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-8 h-8 border-2 border-nebrya-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="episodes-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-heading font-black text-white">
            Épisodes
          </h1>
          <p className="text-nebrya-text-secondary mt-1">
            Gérez tous vos épisodes
          </p>
        </div>
        <Link to="/create">
          <Button
            data-testid="episodes-create-btn"
            className="btn-primary flex items-center gap-2"
          >
            <Plus className="w-5 h-5" />
            Nouvel épisode
          </Button>
        </Link>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-nebrya-text-muted" />
          <Input
            placeholder="Rechercher un épisode..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            data-testid="episodes-search-input"
            className="nebrya-input pl-10"
          />
        </div>
        <Select value={statusFilter} onValueChange={setStatusFilter}>
          <SelectTrigger
            className="w-[180px] nebrya-input"
            data-testid="status-filter-select"
          >
            <SelectValue placeholder="Filtrer par statut" />
          </SelectTrigger>
          <SelectContent className="bg-nebrya-bg-secondary border-nebrya-border">
            <SelectItem value="all">Tous les statuts</SelectItem>
            <SelectItem value="draft">Brouillon</SelectItem>
            <SelectItem value="script_ready">Script prêt</SelectItem>
            <SelectItem value="producing">En production</SelectItem>
            <SelectItem value="completed">Terminé</SelectItem>
            <SelectItem value="uploaded">Publié</SelectItem>
            <SelectItem value="failed">Échoué</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Episodes grid */}
      {filteredEpisodes.length === 0 ? (
        <Card className="nebrya-card">
          <CardContent className="p-12 text-center">
            <Film className="w-16 h-16 text-nebrya-text-muted mx-auto mb-4" />
            <h3 className="text-xl font-heading font-bold text-white mb-2">
              Aucun épisode trouvé
            </h3>
            <p className="text-nebrya-text-secondary mb-6">
              {searchQuery || statusFilter !== 'all'
                ? 'Essayez de modifier vos filtres'
                : 'Commencez par créer votre premier épisode'}
            </p>
            {!searchQuery && statusFilter === 'all' && (
              <Link to="/create">
                <Button className="btn-primary">Créer un épisode</Button>
              </Link>
            )}
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-6">
          {filteredEpisodes.map((episode) => (
            <Card
              key={episode.id}
              className="nebrya-card group"
              data-testid={`episode-card-${episode.id}`}
            >
              <CardContent className="p-0">
                {/* Card header */}
                <div className="p-5 border-b border-nebrya-border">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex-1 min-w-0">
                      <h3 className="text-lg font-heading font-bold text-white truncate group-hover:text-nebrya-primary transition-colors">
                        {episode.title}
                      </h3>
                      <p className="text-sm text-nebrya-text-muted mt-1 line-clamp-2">
                        {episode.description}
                      </p>
                    </div>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <button
                          className="p-2 rounded-lg hover:bg-nebrya-bg-tertiary text-nebrya-text-muted hover:text-white transition-colors"
                          data-testid={`episode-menu-${episode.id}`}
                        >
                          <MoreVertical className="w-4 h-4" />
                        </button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent
                        align="end"
                        className="bg-nebrya-bg-secondary border-nebrya-border"
                      >
                        <DropdownMenuItem asChild>
                          <Link
                            to={`/episodes/${episode.id}`}
                            className="cursor-pointer"
                          >
                            <Eye className="w-4 h-4 mr-2" />
                            Voir détails
                          </Link>
                        </DropdownMenuItem>
                        {episode.status === 'draft' && (
                          <DropdownMenuItem
                            onClick={() => handleLaunchProduction(episode.id)}
                            className="cursor-pointer"
                          >
                            <Play className="w-4 h-4 mr-2" />
                            Lancer production
                          </DropdownMenuItem>
                        )}
                        {episode.youtube_url && (
                          <DropdownMenuItem asChild>
                            <a
                              href={episode.youtube_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="cursor-pointer"
                            >
                              <ExternalLink className="w-4 h-4 mr-2" />
                              Voir sur YouTube
                            </a>
                          </DropdownMenuItem>
                        )}
                        <DropdownMenuItem
                          onClick={() =>
                            handleDelete(episode.id, episode.title)
                          }
                          className="cursor-pointer text-nebrya-error focus:text-nebrya-error"
                        >
                          <Trash2 className="w-4 h-4 mr-2" />
                          Supprimer
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </div>

                {/* Card body */}
                <div className="p-5 space-y-4">
                  <div className="flex flex-wrap gap-2">
                    <span className="px-3 py-1 rounded-full text-xs font-medium bg-nebrya-bg-tertiary text-nebrya-text-secondary">
                      {episode.category}
                    </span>
                    <span className="px-3 py-1 rounded-full text-xs font-medium bg-nebrya-bg-tertiary text-nebrya-text-secondary">
                      {episode.tone}
                    </span>
                    <span className="px-3 py-1 rounded-full text-xs font-medium bg-nebrya-bg-tertiary text-nebrya-text-secondary">
                      {episode.duration}
                    </span>
                  </div>

                  <div className="flex items-center justify-between">
                    <StatusBadge status={episode.status} />
                    <div className="flex items-center text-xs text-nebrya-text-muted">
                      <Calendar className="w-3.5 h-3.5 mr-1.5" />
                      {formatDate(episode.created_at)}
                    </div>
                  </div>
                </div>

                {/* Card footer */}
                <Link
                  to={`/episodes/${episode.id}`}
                  className="flex items-center justify-center gap-2 p-4 border-t border-nebrya-border text-nebrya-text-secondary hover:text-white hover:bg-nebrya-bg-tertiary transition-colors"
                >
                  <span className="text-sm font-medium">Voir les détails</span>
                  <ArrowRight className="w-4 h-4" />
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
};

export default Episodes;
