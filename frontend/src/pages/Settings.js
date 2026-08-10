import React, { useState, useEffect } from 'react';
import { settingsAPI, voicesAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Switch } from '../components/ui/switch';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { Settings as SettingsIcon, Webhook, Key, TestTube, Loader2, Save, CheckCircle, Mic, Play, Volume2, Euro } from 'lucide-react';
import { toast } from 'sonner';

const Settings = () => {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [voices, setVoices] = useState([]);
  const [voicesLoading, setVoicesLoading] = useState(false);
  const [playingPreview, setPlayingPreview] = useState(null);
  const [form, setForm] = useState({
    webhook_url: '',
    webhook_secret: '',
    test_mode: true,
    voice_id: '',
    voice_name: '',
    price_gpt_per_1k_tokens: 0.005,
    price_elevenlabs_per_1k_chars: 0.18,
    price_dalle_per_image: 0.04,
  });

  useEffect(() => {
    fetchSettings();
    fetchVoices();
  }, []);

  const fetchSettings = async () => {
    try {
      const response = await settingsAPI.get();
      setSettings(response.data);
      setForm({
        webhook_url: response.data.webhook_url || '',
        webhook_secret: response.data.webhook_secret || '',
        test_mode: response.data.test_mode ?? true,
        voice_id: response.data.voice_id || '',
        voice_name: response.data.voice_name || '',
        price_gpt_per_1k_tokens: response.data.price_gpt_per_1k_tokens ?? 0.005,
        price_elevenlabs_per_1k_chars: response.data.price_elevenlabs_per_1k_chars ?? 0.18,
        price_dalle_per_image: response.data.price_dalle_per_image ?? 0.04,
      });
    } catch (error) {
      toast.error('Erreur lors du chargement des paramètres');
    } finally {
      setLoading(false);
    }
  };

  const fetchVoices = async () => {
    setVoicesLoading(true);
    try {
      const response = await voicesAPI.getAll();
      setVoices(response.data.voices || []);
    } catch (error) {
      console.error('Failed to fetch voices:', error);
      toast.error('Impossible de charger les voix ElevenLabs');
    } finally {
      setVoicesLoading(false);
    }
  };

  const handleVoiceChange = (voiceId) => {
    const voice = voices.find((v) => v.voice_id === voiceId);
    setForm({
      ...form,
      voice_id: voiceId,
      voice_name: voice ? voice.name : '',
    });
  };

  const playPreview = (previewUrl, voiceId) => {
    if (playingPreview === voiceId) {
      setPlayingPreview(null);
      return;
    }
    setPlayingPreview(voiceId);
    const audio = new Audio(previewUrl);
    audio.onended = () => setPlayingPreview(null);
    audio.onerror = () => setPlayingPreview(null);
    audio.play().catch(() => setPlayingPreview(null));
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const payload = { ...form };
      if (!payload.voice_id) {
        delete payload.voice_id;
        delete payload.voice_name;
      }
      await settingsAPI.update(payload);
      toast.success('Paramètres enregistrés');
      fetchSettings();
    } catch (error) {
      toast.error('Erreur lors de la sauvegarde');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="w-8 h-8 border-2 border-nebrya-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const frenchVoices = voices.filter((v) => v.is_french);
  const otherVoices = voices.filter((v) => !v.is_french);

  return (
    <div className="max-w-3xl mx-auto space-y-8" data-testid="settings-page">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-heading font-black text-white flex items-center gap-3">
          <SettingsIcon className="w-8 h-8 text-nebrya-primary" />
          Paramètres
        </h1>
        <p className="text-nebrya-text-secondary mt-2">
          Configurez votre connexion n8n et les options de production
        </p>
      </div>

      {/* Voice Selector */}
      <Card className="nebrya-card" data-testid="voice-selector-card">
        <CardHeader className="border-b border-nebrya-border">
          <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
            <Mic className="w-5 h-5 text-nebrya-secondary" />
            Voix du narrateur
          </CardTitle>
          <CardDescription className="text-nebrya-text-muted">
            Choisissez la voix ElevenLabs utilisée pour la narration des épisodes
          </CardDescription>
        </CardHeader>
        <CardContent className="p-6 space-y-4">
          {voicesLoading ? (
            <div className="flex items-center gap-3 py-4">
              <Loader2 className="w-5 h-5 animate-spin text-nebrya-primary" />
              <span className="text-sm text-nebrya-text-secondary">Chargement des voix ElevenLabs...</span>
            </div>
          ) : voices.length > 0 ? (
            <>
              <div className="form-group">
                <Label className="form-label">Voix sélectionnée</Label>
                <Select
                  value={form.voice_id || 'default'}
                  onValueChange={(val) => handleVoiceChange(val === 'default' ? '' : val)}
                >
                  <SelectTrigger className="nebrya-input" data-testid="voice-select-trigger">
                    <SelectValue placeholder="Voix par défaut (Thomas)" />
                  </SelectTrigger>
                  <SelectContent className="bg-nebrya-bg-secondary border-nebrya-border max-h-[300px]">
                    <SelectItem value="default">
                      Par défaut (Thomas - FR narratif)
                    </SelectItem>
                    {frenchVoices.length > 0 && (
                      <>
                        <div className="px-2 py-1.5 text-xs font-semibold text-nebrya-primary uppercase tracking-wider">
                          Voix francophones
                        </div>
                        {frenchVoices.map((v) => (
                          <SelectItem key={v.voice_id} value={v.voice_id}>
                            {v.name} {v.labels?.gender ? `(${v.labels.gender})` : ''} {v.category ? `- ${v.category}` : ''}
                          </SelectItem>
                        ))}
                      </>
                    )}
                    {otherVoices.length > 0 && (
                      <>
                        <div className="px-2 py-1.5 text-xs font-semibold text-nebrya-text-muted uppercase tracking-wider">
                          Autres voix
                        </div>
                        {otherVoices.map((v) => (
                          <SelectItem key={v.voice_id} value={v.voice_id}>
                            {v.name} {v.labels?.language ? `(${v.labels.language})` : ''} {v.category ? `- ${v.category}` : ''}
                          </SelectItem>
                        ))}
                      </>
                    )}
                  </SelectContent>
                </Select>
              </div>

              {/* Current voice preview */}
              {form.voice_id && (() => {
                const selected = voices.find((v) => v.voice_id === form.voice_id);
                if (!selected) return null;
                return (
                  <div className="flex items-center gap-3 p-3 rounded-lg bg-nebrya-bg-tertiary" data-testid="selected-voice-info">
                    <div className="w-10 h-10 rounded-full bg-nebrya-primary/20 flex items-center justify-center">
                      <Volume2 className="w-5 h-5 text-nebrya-primary" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <p className="text-sm font-medium text-white">{selected.name}</p>
                      <p className="text-xs text-nebrya-text-muted">
                        {selected.labels?.gender || ''} {selected.labels?.language || ''} {selected.labels?.accent ? `- ${selected.labels.accent}` : ''}
                      </p>
                    </div>
                    {selected.preview_url && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => playPreview(selected.preview_url, selected.voice_id)}
                        className="text-nebrya-primary hover:text-nebrya-primary-hover"
                        data-testid="play-voice-preview-btn"
                      >
                        <Play className="w-4 h-4 mr-1" />
                        {playingPreview === selected.voice_id ? 'Lecture...' : 'Écouter'}
                      </Button>
                    )}
                  </div>
                );
              })()}

              {!form.voice_id && (
                <p className="text-xs text-nebrya-text-muted">
                  Voix par défaut : Thomas (voix grave narrative française). Changez pour personnaliser le narrateur.
                </p>
              )}

              {/* Custom voice ID input */}
              <div className="pt-2 border-t border-nebrya-border">
                <Label className="text-xs text-nebrya-text-muted">Voice ID personnalisé (optionnel)</Label>
                <Input
                  value={form.voice_id || ''}
                  onChange={(e) => setForm({ ...form, voice_id: e.target.value, voice_name: 'Custom' })}
                  placeholder="Collez un voice_id ElevenLabs ici"
                  className="nebrya-input mt-1 text-xs font-mono"
                  data-testid="custom-voice-id-input"
                />
              </div>
            </>
          ) : (
            <div className="text-center py-4">
              <p className="text-sm text-nebrya-text-secondary">
                Aucune voix disponible. Vérifiez votre clé API ElevenLabs.
              </p>
              <Button
                variant="outline"
                size="sm"
                onClick={fetchVoices}
                className="mt-3 btn-secondary"
                data-testid="retry-voices-btn"
              >
                Réessayer
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Webhook Configuration */}
      <Card className="nebrya-card">
        <CardHeader className="border-b border-nebrya-border">
          <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
            <Webhook className="w-5 h-5 text-nebrya-primary" />
            Configuration Webhook n8n
          </CardTitle>
          <CardDescription className="text-nebrya-text-muted">
            Connectez votre workflow n8n pour automatiser la production
          </CardDescription>
        </CardHeader>
        <CardContent className="p-6 space-y-6">
          <div className="form-group">
            <Label htmlFor="webhook_url" className="form-label">
              URL du Webhook
            </Label>
            <Input
              id="webhook_url"
              value={form.webhook_url}
              onChange={(e) => setForm({ ...form, webhook_url: e.target.value })}
              placeholder="https://votre-instance-n8n.com/webhook/..."
              className="nebrya-input"
              data-testid="settings-webhook-url-input"
            />
          </div>

          <div className="form-group">
            <Label htmlFor="webhook_secret" className="form-label flex items-center gap-2">
              <Key className="w-4 h-4" />
              Secret du Webhook
            </Label>
            <Input
              id="webhook_secret"
              type="password"
              value={form.webhook_secret}
              onChange={(e) => setForm({ ...form, webhook_secret: e.target.value })}
              placeholder="Votre clé secrète pour sécuriser les appels"
              className="nebrya-input"
              data-testid="settings-webhook-secret-input"
            />
          </div>
        </CardContent>
      </Card>

      {/* Test Mode */}
      <Card className="nebrya-card">
        <CardHeader className="border-b border-nebrya-border">
          <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
            <TestTube className="w-5 h-5 text-nebrya-secondary" />
            Mode de test
          </CardTitle>
          <CardDescription className="text-nebrya-text-muted">
            Activez le mode test pour utiliser le pipeline interne au lieu du webhook
          </CardDescription>
        </CardHeader>
        <CardContent className="p-6">
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <Label className="text-white font-medium">Mode test activé</Label>
              <p className="text-sm text-nebrya-text-muted">
                {form.test_mode
                  ? 'Pipeline de production interne (GPT + ElevenLabs + DALL-E + FFmpeg)'
                  : 'Les appels webhook sont envoyés au serveur n8n'}
              </p>
            </div>
            <Switch
              checked={form.test_mode}
              onCheckedChange={(checked) => setForm({ ...form, test_mode: checked })}
              data-testid="settings-test-mode-switch"
            />
          </div>

          {form.test_mode && (
            <div className="mt-4 p-4 rounded-lg bg-amber-500/10 border border-amber-500/20">
              <p className="text-sm text-amber-400 flex items-center gap-2">
                <TestTube className="w-4 h-4" />
                Mode test actif — production via le pipeline interne
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Pricing / Tarifs unitaires */}
      <Card className="nebrya-card" data-testid="pricing-card">
        <CardHeader className="border-b border-nebrya-border">
          <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
            <Euro className="w-5 h-5 text-emerald-400" />
            Tarifs unitaires
          </CardTitle>
          <CardDescription className="text-nebrya-text-muted">
            Définissez les coûts unitaires pour l'estimation avant production. Ces valeurs sont utilisées pour calculer le coût estimé de chaque épisode.
          </CardDescription>
        </CardHeader>
        <CardContent className="p-6 space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
            <div className="form-group">
              <Label className="form-label text-sm">GPT-4o (€ / 1k tokens)</Label>
              <Input
                type="number"
                step="0.001"
                min="0"
                value={form.price_gpt_per_1k_tokens}
                onChange={(e) => setForm({ ...form, price_gpt_per_1k_tokens: parseFloat(e.target.value) || 0 })}
                className="nebrya-input"
                data-testid="price-gpt-input"
              />
              <p className="text-xs text-nebrya-text-muted mt-1">Génération du script</p>
            </div>
            <div className="form-group">
              <Label className="form-label text-sm">ElevenLabs (€ / 1k caractères)</Label>
              <Input
                type="number"
                step="0.01"
                min="0"
                value={form.price_elevenlabs_per_1k_chars}
                onChange={(e) => setForm({ ...form, price_elevenlabs_per_1k_chars: parseFloat(e.target.value) || 0 })}
                className="nebrya-input"
                data-testid="price-elevenlabs-input"
              />
              <p className="text-xs text-nebrya-text-muted mt-1">Narration vocale</p>
            </div>
            <div className="form-group">
              <Label className="form-label text-sm">DALL-E (€ / image)</Label>
              <Input
                type="number"
                step="0.01"
                min="0"
                value={form.price_dalle_per_image}
                onChange={(e) => setForm({ ...form, price_dalle_per_image: parseFloat(e.target.value) || 0 })}
                className="nebrya-input"
                data-testid="price-dalle-input"
              />
              <p className="text-xs text-nebrya-text-muted mt-1">Images des scènes</p>
            </div>
          </div>
          <div className="p-3 rounded-lg bg-nebrya-bg-tertiary">
            <p className="text-xs text-nebrya-text-muted">
              Ces tarifs servent à calculer une estimation indicative du coût avant de lancer la production. Ajustez-les selon votre abonnement ou vos tarifs réels.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Save Button */}
      <div className="flex items-center justify-end gap-4">
        {settings && (
          <p className="text-sm text-nebrya-text-muted flex items-center gap-2">
            <CheckCircle className="w-4 h-4 text-nebrya-success" />
            Dernière sauvegarde:{' '}
            {new Intl.DateTimeFormat('fr-FR', {
              day: 'numeric',
              month: 'short',
              hour: '2-digit',
              minute: '2-digit',
            }).format(new Date(settings.updated_at))}
          </p>
        )}
        <Button
          onClick={handleSave}
          disabled={saving}
          className="btn-primary min-w-[180px]"
          data-testid="settings-save-btn"
        >
          {saving ? (
            <>
              <Loader2 className="w-5 h-5 mr-2 animate-spin" />
              Sauvegarde...
            </>
          ) : (
            <>
              <Save className="w-5 h-5 mr-2" />
              Enregistrer
            </>
          )}
        </Button>
      </div>
    </div>
  );
};

export default Settings;
