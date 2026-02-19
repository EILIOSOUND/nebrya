import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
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
import { Loader2, Sparkles, Film, Clock, Mic } from 'lucide-react';
import { toast } from 'sonner';

const categories = [
  'Fantômes & Apparitions',
  'Lieux Hantés',
  'Cryptides',
  'Phénomènes Inexpliqués',
  'Disparitions Mystérieuses',
  'Légendes Urbaines',
  'Ovnis & Extraterrestres',
  'Malédictions',
  'Créatures Surnaturelles',
  'Affaires Non Résolues',
];

const tones = [
  { value: 'mysterieux', label: 'Mystérieux', description: 'Ambiance énigmatique et intrigante' },
  { value: 'terreur', label: 'Terreur', description: 'Atmosphère sombre et effrayante' },
  { value: 'documentaire', label: 'Documentaire', description: 'Approche factuelle et analytique' },
  { value: 'enquete', label: 'Enquête', description: 'Style investigation journalistique' },
  { value: 'contemplatif', label: 'Contemplatif', description: 'Réflexion profonde et philosophique' },
];

const CreateEpisode = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    title: '',
    description: '',
    category: '',
    tone: '',
    duration: '12-15 min',
    format: 'Long',
  });

  const handleChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!form.title || !form.description || !form.category || !form.tone) {
      toast.error('Veuillez remplir tous les champs obligatoires');
      return;
    }

    setLoading(true);
    try {
      const response = await episodesAPI.create(form);
      toast.success('Épisode créé avec succès');
      navigate(`/episodes/${response.data.id}`);
    } catch (error) {
      const message = error.response?.data?.detail || 'Erreur lors de la création';
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8" data-testid="create-episode-page">
      {/* Header */}
      <div className="text-center space-y-3">
        <div className="w-16 h-16 rounded-2xl bg-nebrya-primary/20 flex items-center justify-center mx-auto">
          <Film className="w-8 h-8 text-nebrya-primary" />
        </div>
        <h1 className="text-3xl font-heading font-black text-white">
          Créer un nouvel épisode
        </h1>
        <p className="text-nebrya-text-secondary max-w-lg mx-auto">
          Définissez les paramètres de votre documentaire paranormal
        </p>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit}>
        <Card className="nebrya-card">
          <CardHeader className="border-b border-nebrya-border">
            <CardTitle className="text-lg font-heading font-bold text-white flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-nebrya-secondary" />
              Informations de l'épisode
            </CardTitle>
          </CardHeader>
          <CardContent className="p-6 space-y-6">
            {/* Title */}
            <div className="form-group">
              <Label htmlFor="title" className="form-label">
                Titre de l'épisode *
              </Label>
              <Input
                id="title"
                value={form.title}
                onChange={(e) => handleChange('title', e.target.value)}
                placeholder="Ex: Le Mystère de la Maison Hantée de Mortemer"
                className="nebrya-input"
                data-testid="create-title-input"
              />
            </div>

            {/* Description */}
            <div className="form-group">
              <Label htmlFor="description" className="form-label">
                Description du cas *
              </Label>
              <Textarea
                id="description"
                value={form.description}
                onChange={(e) => handleChange('description', e.target.value)}
                placeholder="Décrivez l'affaire, le contexte historique, les témoignages connus..."
                className="nebrya-input min-h-[150px]"
                data-testid="create-description-input"
              />
              <p className="text-xs text-nebrya-text-muted mt-2">
                Plus la description est détaillée, plus le script sera précis
              </p>
            </div>

            {/* Category and Tone */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="form-group">
                <Label className="form-label">Catégorie *</Label>
                <Select
                  value={form.category}
                  onValueChange={(value) => handleChange('category', value)}
                >
                  <SelectTrigger
                    className="nebrya-input"
                    data-testid="create-category-select"
                  >
                    <SelectValue placeholder="Sélectionnez une catégorie" />
                  </SelectTrigger>
                  <SelectContent className="bg-nebrya-bg-secondary border-nebrya-border">
                    {categories.map((cat) => (
                      <SelectItem key={cat} value={cat}>
                        {cat}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="form-group">
                <Label className="form-label">Ton *</Label>
                <Select
                  value={form.tone}
                  onValueChange={(value) => handleChange('tone', value)}
                >
                  <SelectTrigger
                    className="nebrya-input"
                    data-testid="create-tone-select"
                  >
                    <SelectValue placeholder="Sélectionnez un ton" />
                  </SelectTrigger>
                  <SelectContent className="bg-nebrya-bg-secondary border-nebrya-border">
                    {tones.map((tone) => (
                      <SelectItem key={tone.value} value={tone.value}>
                        <div>
                          <span className="font-medium">{tone.label}</span>
                          <span className="text-nebrya-text-muted text-xs ml-2">
                            - {tone.description}
                          </span>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>

            {/* Duration and Format */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="form-group">
                <Label className="form-label flex items-center gap-2">
                  <Clock className="w-4 h-4 text-nebrya-text-muted" />
                  Durée cible
                </Label>
                <Select
                  value={form.duration}
                  onValueChange={(value) => handleChange('duration', value)}
                >
                  <SelectTrigger
                    className="nebrya-input"
                    data-testid="create-duration-select"
                  >
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent className="bg-nebrya-bg-secondary border-nebrya-border">
                    <SelectItem value="8-10 min">8-10 minutes</SelectItem>
                    <SelectItem value="10-12 min">10-12 minutes</SelectItem>
                    <SelectItem value="12-15 min">12-15 minutes (Recommandé)</SelectItem>
                    <SelectItem value="15-20 min">15-20 minutes</SelectItem>
                    <SelectItem value="20-30 min">20-30 minutes</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="form-group">
                <Label className="form-label flex items-center gap-2">
                  <Mic className="w-4 h-4 text-nebrya-text-muted" />
                  Format
                </Label>
                <Select
                  value={form.format}
                  onValueChange={(value) => handleChange('format', value)}
                >
                  <SelectTrigger
                    className="nebrya-input"
                    data-testid="create-format-select"
                  >
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent className="bg-nebrya-bg-secondary border-nebrya-border">
                    <SelectItem value="Long">
                      Long format (YouTube standard)
                    </SelectItem>
                    <SelectItem value="Short">
                      Short format (Vertical/Shorts)
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Submit */}
        <div className="flex items-center justify-end gap-4 mt-6">
          <Button
            type="button"
            variant="outline"
            onClick={() => navigate('/episodes')}
            className="btn-secondary"
          >
            Annuler
          </Button>
          <Button
            type="submit"
            disabled={loading}
            className="btn-primary min-w-[200px]"
            data-testid="create-episode-submit-btn"
          >
            {loading ? (
              <>
                <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                Création...
              </>
            ) : (
              <>
                <Sparkles className="w-5 h-5 mr-2" />
                Créer l'épisode
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default CreateEpisode;
