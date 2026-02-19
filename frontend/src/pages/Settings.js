import React, { useState, useEffect } from 'react';
import { settingsAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Switch } from '../components/ui/switch';
import { Settings as SettingsIcon, Webhook, Key, TestTube, Loader2, Save, CheckCircle } from 'lucide-react';
import { toast } from 'sonner';

const Settings = () => {
  const [settings, setSettings] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    webhook_url: '',
    webhook_secret: '',
    test_mode: true,
  });

  useEffect(() => {
    fetchSettings();
  }, []);

  const fetchSettings = async () => {
    try {
      const response = await settingsAPI.get();
      setSettings(response.data);
      setForm({
        webhook_url: response.data.webhook_url || '',
        webhook_secret: response.data.webhook_secret || '',
        test_mode: response.data.test_mode ?? true,
      });
    } catch (error) {
      toast.error('Erreur lors du chargement des paramètres');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await settingsAPI.update(form);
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
            <p className="text-xs text-nebrya-text-muted mt-2">
              L'URL de votre endpoint n8n pour déclencher la production
            </p>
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
            <p className="text-xs text-nebrya-text-muted mt-2">
              Utilisé pour valider les callbacks de n8n (header X-Webhook-Secret)
            </p>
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
            Activez le mode test pour simuler les appels sans envoyer au webhook
          </CardDescription>
        </CardHeader>
        <CardContent className="p-6">
          <div className="flex items-center justify-between">
            <div className="space-y-1">
              <Label className="text-white font-medium">Mode test activé</Label>
              <p className="text-sm text-nebrya-text-muted">
                {form.test_mode
                  ? 'Les appels webhook sont simulés'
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
                Mode test actif - les productions ne seront pas envoyées à n8n
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* API Keys (Future) */}
      <Card className="nebrya-card opacity-60">
        <CardHeader className="border-b border-nebrya-border">
          <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
            <Key className="w-5 h-5 text-nebrya-text-muted" />
            Clés API (Bientôt disponible)
          </CardTitle>
          <CardDescription className="text-nebrya-text-muted">
            Intégrations futures : ElevenLabs, OpenAI, etc.
          </CardDescription>
        </CardHeader>
        <CardContent className="p-6">
          <div className="text-center py-8">
            <p className="text-nebrya-text-secondary">
              Cette section sera disponible dans une prochaine mise à jour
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
