import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { statsAPI, episodesAPI, activityAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { ScrollArea } from '../components/ui/scroll-area';
import StatusBadge from '../components/StatusBadge';
import {
  Plus,
  Film,
  PlayCircle,
  CheckCircle2,
  Upload,
  AlertCircle,
  Clock,
  ArrowRight,
  Activity,
  TrendingUp,
  FileText,
} from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '../lib/utils';

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [recentEpisodes, setRecentEpisodes] = useState([]);
  const [activityLogs, setActivityLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [statsRes, episodesRes, activityRes] = await Promise.all([
        statsAPI.get(),
        episodesAPI.getAll(),
        activityAPI.getLogs(10),
      ]);
      setStats(statsRes.data);
      setRecentEpisodes(episodesRes.data.slice(0, 5));
      setActivityLogs(activityRes.data);
    } catch (error) {
      toast.error('Erreur lors du chargement des données');
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return new Intl.DateTimeFormat('fr-FR', {
      day: 'numeric',
      month: 'short',
      hour: '2-digit',
      minute: '2-digit',
    }).format(date);
  };

  const getActionLabel = (action) => {
    const labels = {
      created: 'a créé',
      updated: 'a modifié',
      deleted: 'a supprimé',
      script_generated: 'a généré le script de',
      production_launched: 'a lancé la production de',
      settings_updated: 'a mis à jour',
      status_changed_to_completed: 'a terminé',
      status_changed_to_uploaded: 'a publié',
      status_changed_to_failed: 'a échoué',
    };
    return labels[action] || action;
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-8 h-8 border-2 border-nebrya-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="dashboard-page">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-heading font-black text-white">
            Tableau de bord
          </h1>
          <p className="text-nebrya-text-secondary mt-1">
            Vue d'ensemble de votre production
          </p>
        </div>
        <Link to="/create">
          <Button
            data-testid="dashboard-create-btn"
            className="btn-primary flex items-center gap-2"
          >
            <Plus className="w-5 h-5" />
            Créer un épisode
          </Button>
        </Link>
      </div>

      {/* Stats Grid - Bento style */}
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-4">
        {/* Total - Large */}
        <Card className="col-span-2 nebrya-card bg-gradient-to-br from-nebrya-bg-secondary to-nebrya-bg-tertiary">
          <CardContent className="p-6">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-nebrya-text-muted text-sm font-medium uppercase tracking-wider">
                  Total épisodes
                </p>
                <p className="text-5xl font-heading font-black text-white mt-2">
                  {stats?.total || 0}
                </p>
              </div>
              <div className="w-14 h-14 rounded-xl bg-nebrya-primary/20 flex items-center justify-center">
                <Film className="w-7 h-7 text-nebrya-primary" />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* In Production */}
        <Card className="nebrya-card">
          <CardContent className="p-5">
            <div className="flex items-center justify-between mb-3">
              <PlayCircle className="w-5 h-5 text-amber-400" />
              <span className="text-xs text-amber-400 font-medium">En cours</span>
            </div>
            <p className="text-3xl font-heading font-bold text-white">
              {stats?.in_production || 0}
            </p>
            <p className="text-xs text-nebrya-text-muted mt-1">En production</p>
          </CardContent>
        </Card>

        {/* Completed */}
        <Card className="nebrya-card">
          <CardContent className="p-5">
            <div className="flex items-center justify-between mb-3">
              <CheckCircle2 className="w-5 h-5 text-emerald-400" />
              <TrendingUp className="w-4 h-4 text-emerald-400" />
            </div>
            <p className="text-3xl font-heading font-bold text-white">
              {stats?.completed || 0}
            </p>
            <p className="text-xs text-nebrya-text-muted mt-1">Terminés</p>
          </CardContent>
        </Card>

        {/* Uploaded */}
        <Card className="nebrya-card">
          <CardContent className="p-5">
            <div className="flex items-center justify-between mb-3">
              <Upload className="w-5 h-5 text-fuchsia-400" />
            </div>
            <p className="text-3xl font-heading font-bold text-white">
              {stats?.uploaded || 0}
            </p>
            <p className="text-xs text-nebrya-text-muted mt-1">Publiés</p>
          </CardContent>
        </Card>

        {/* Failed */}
        <Card className="nebrya-card">
          <CardContent className="p-5">
            <div className="flex items-center justify-between mb-3">
              <AlertCircle className="w-5 h-5 text-red-400" />
            </div>
            <p className="text-3xl font-heading font-bold text-white">
              {stats?.failed || 0}
            </p>
            <p className="text-xs text-nebrya-text-muted mt-1">Échoués</p>
          </CardContent>
        </Card>
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Production Queue */}
        <Card className="lg:col-span-8 nebrya-card">
          <CardHeader className="border-b border-nebrya-border">
            <div className="flex items-center justify-between">
              <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
                <Clock className="w-5 h-5 text-nebrya-primary" />
                File de production
              </CardTitle>
              <Link to="/episodes">
                <Button variant="ghost" className="btn-ghost text-sm">
                  Voir tout
                  <ArrowRight className="w-4 h-4 ml-1" />
                </Button>
              </Link>
            </div>
          </CardHeader>
          <CardContent className="p-0">
            {recentEpisodes.length === 0 ? (
              <div className="p-12 text-center">
                <Film className="w-12 h-12 text-nebrya-text-muted mx-auto mb-4" />
                <p className="text-nebrya-text-secondary">
                  Aucun épisode pour le moment
                </p>
                <Link to="/create">
                  <Button className="btn-primary mt-4">
                    Créer votre premier épisode
                  </Button>
                </Link>
              </div>
            ) : (
              <div className="divide-y divide-nebrya-border">
                {recentEpisodes.map((episode, index) => (
                  <Link
                    key={episode.id}
                    to={`/episodes/${episode.id}`}
                    className={cn(
                      'flex items-center gap-4 p-4 hover:bg-nebrya-bg-tertiary transition-colors',
                      index === 0 && 'rounded-t-xl',
                      index === recentEpisodes.length - 1 && 'rounded-b-xl'
                    )}
                    data-testid={`queue-item-${episode.id}`}
                  >
                    <div className="w-10 h-10 rounded-lg bg-nebrya-bg-tertiary flex items-center justify-center">
                      <FileText className="w-5 h-5 text-nebrya-text-muted" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-white font-medium truncate">
                        {episode.title}
                      </p>
                      <p className="text-xs text-nebrya-text-muted">
                        {episode.category} • {episode.duration}
                      </p>
                    </div>
                    <StatusBadge status={episode.status} size="sm" />
                    <ArrowRight className="w-4 h-4 text-nebrya-text-muted" />
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Activity Log */}
        <Card className="lg:col-span-4 nebrya-card">
          <CardHeader className="border-b border-nebrya-border">
            <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
              <Activity className="w-5 h-5 text-nebrya-secondary" />
              Activité récente
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <ScrollArea className="h-[400px]">
              {activityLogs.length === 0 ? (
                <div className="p-8 text-center">
                  <Activity className="w-10 h-10 text-nebrya-text-muted mx-auto mb-3" />
                  <p className="text-sm text-nebrya-text-secondary">
                    Aucune activité récente
                  </p>
                </div>
              ) : (
                <div className="divide-y divide-nebrya-border">
                  {activityLogs.map((log) => (
                    <div
                      key={log.id}
                      className="activity-item px-4 py-3"
                      data-testid={`activity-${log.id}`}
                    >
                      <div className="w-2 h-2 rounded-full bg-nebrya-primary mt-2" />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm text-white">
                          <span className="font-medium">{log.user_name}</span>{' '}
                          <span className="text-nebrya-text-secondary">
                            {getActionLabel(log.action)}
                          </span>{' '}
                          <span className="font-medium text-nebrya-primary">
                            {log.entity_title}
                          </span>
                        </p>
                        <p className="text-xs text-nebrya-text-muted mt-1">
                          {formatDate(log.created_at)}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </ScrollArea>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Dashboard;
