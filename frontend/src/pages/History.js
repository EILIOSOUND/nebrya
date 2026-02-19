import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { activityAPI, episodesAPI } from '../lib/api';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { ScrollArea } from '../components/ui/scroll-area';
import {
  History as HistoryIcon,
  Film,
  FileText,
  Settings,
  Trash2,
  Play,
  Check,
  Upload,
  AlertTriangle,
  ArrowRight,
} from 'lucide-react';
import { toast } from 'sonner';
import { cn } from '../lib/utils';

const actionIcons = {
  created: FileText,
  updated: FileText,
  deleted: Trash2,
  script_generated: FileText,
  production_launched: Play,
  settings_updated: Settings,
  status_changed_to_completed: Check,
  status_changed_to_uploaded: Upload,
  status_changed_to_failed: AlertTriangle,
};

const actionColors = {
  created: 'text-nebrya-success',
  updated: 'text-nebrya-info',
  deleted: 'text-nebrya-error',
  script_generated: 'text-nebrya-primary',
  production_launched: 'text-amber-400',
  settings_updated: 'text-nebrya-text-secondary',
  status_changed_to_completed: 'text-emerald-400',
  status_changed_to_uploaded: 'text-fuchsia-400',
  status_changed_to_failed: 'text-red-400',
};

const History = () => {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchLogs();
  }, []);

  const fetchLogs = async () => {
    try {
      const response = await activityAPI.getLogs(50);
      setLogs(response.data);
    } catch (error) {
      toast.error("Erreur lors du chargement de l'historique");
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diff = now - date;
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));

    if (days === 0) {
      return `Aujourd'hui à ${date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}`;
    } else if (days === 1) {
      return `Hier à ${date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })}`;
    } else if (days < 7) {
      return `Il y a ${days} jours`;
    } else {
      return new Intl.DateTimeFormat('fr-FR', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
      }).format(date);
    }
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
      status_changed_to_failed: 'a échoué pour',
    };
    return labels[action] || action;
  };

  // Group logs by date
  const groupedLogs = logs.reduce((acc, log) => {
    const date = new Date(log.created_at).toDateString();
    if (!acc[date]) {
      acc[date] = [];
    }
    acc[date].push(log);
    return acc;
  }, {});

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-8 h-8 border-2 border-nebrya-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-8" data-testid="history-page">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-heading font-black text-white flex items-center gap-3">
          <HistoryIcon className="w-8 h-8 text-nebrya-secondary" />
          Historique
        </h1>
        <p className="text-nebrya-text-secondary mt-2">
          Toutes les actions effectuées sur vos épisodes
        </p>
      </div>

      {/* Timeline */}
      {logs.length === 0 ? (
        <Card className="nebrya-card">
          <CardContent className="p-12 text-center">
            <HistoryIcon className="w-16 h-16 text-nebrya-text-muted mx-auto mb-4" />
            <h3 className="text-xl font-heading font-bold text-white mb-2">
              Aucune activité
            </h3>
            <p className="text-nebrya-text-secondary mb-6">
              Commencez par créer un épisode pour voir l'historique
            </p>
            <Link to="/create">
              <button className="btn-primary inline-flex items-center gap-2">
                <Film className="w-5 h-5" />
                Créer un épisode
              </button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <Card className="nebrya-card">
          <CardHeader className="border-b border-nebrya-border">
            <CardTitle className="text-lg font-heading font-bold text-white">
              Journal d'activité
            </CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <ScrollArea className="h-[600px]">
              {Object.entries(groupedLogs).map(([date, dateLogs]) => (
                <div key={date}>
                  {/* Date header */}
                  <div className="sticky top-0 z-10 px-6 py-3 bg-nebrya-bg-tertiary border-b border-nebrya-border">
                    <p className="text-sm font-medium text-nebrya-text-secondary">
                      {new Date(date).toLocaleDateString('fr-FR', {
                        weekday: 'long',
                        day: 'numeric',
                        month: 'long',
                        year: 'numeric',
                      })}
                    </p>
                  </div>

                  {/* Logs for this date */}
                  <div className="divide-y divide-nebrya-border">
                    {dateLogs.map((log) => {
                      const Icon = actionIcons[log.action] || FileText;
                      const iconColor = actionColors[log.action] || 'text-nebrya-text-muted';

                      return (
                        <div
                          key={log.id}
                          className="flex items-start gap-4 px-6 py-4 hover:bg-nebrya-bg-tertiary/50 transition-colors"
                          data-testid={`history-item-${log.id}`}
                        >
                          {/* Icon */}
                          <div
                            className={cn(
                              'w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0',
                              'bg-nebrya-bg-tertiary'
                            )}
                          >
                            <Icon className={cn('w-5 h-5', iconColor)} />
                          </div>

                          {/* Content */}
                          <div className="flex-1 min-w-0">
                            <p className="text-white">
                              <span className="font-medium">{log.user_name}</span>{' '}
                              <span className="text-nebrya-text-secondary">
                                {getActionLabel(log.action)}
                              </span>{' '}
                              {log.entity_type === 'episode' ? (
                                <Link
                                  to={`/episodes/${log.entity_id}`}
                                  className="font-medium text-nebrya-primary hover:text-nebrya-primary-hover transition-colors"
                                >
                                  {log.entity_title}
                                </Link>
                              ) : (
                                <span className="font-medium">{log.entity_title}</span>
                              )}
                            </p>
                            <p className="text-xs text-nebrya-text-muted mt-1">
                              {formatDate(log.created_at)}
                            </p>
                          </div>

                          {/* Link arrow */}
                          {log.entity_type === 'episode' && (
                            <Link
                              to={`/episodes/${log.entity_id}`}
                              className="p-2 rounded-lg hover:bg-nebrya-border text-nebrya-text-muted hover:text-white transition-colors"
                            >
                              <ArrowRight className="w-4 h-4" />
                            </Link>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </ScrollArea>
          </CardContent>
        </Card>
      )}
    </div>
  );
};

export default History;
