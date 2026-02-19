import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Loader2, Eye, EyeOff, Zap } from 'lucide-react';
import { toast } from 'sonner';

const Register = () => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (password !== confirmPassword) {
      toast.error('Les mots de passe ne correspondent pas');
      return;
    }

    if (password.length < 6) {
      toast.error('Le mot de passe doit contenir au moins 6 caractères');
      return;
    }

    setLoading(true);

    try {
      await register(name, email, password);
      toast.success('Compte créé avec succès');
      navigate('/');
    } catch (error) {
      const message = error.response?.data?.detail || 'Erreur lors de la création du compte';
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-nebrya-bg flex">
      {/* Left side - Visual */}
      <div className="hidden lg:flex flex-1 relative overflow-hidden">
        <div
          className="absolute inset-0 bg-cover bg-center"
          style={{
            backgroundImage: `url('https://images.unsplash.com/photo-1744726666136-7b923572a561?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1NTZ8MHwxfHNlYXJjaHwyfHxteXN0ZXJpb3VzJTIwYWJzdHJhY3QlMjBkYXJrJTIwYmFja2dyb3VuZCUyMHBhcmFub3JtYWwlMjB0ZWNobm9sb2d5fGVufDB8fHx8MTc3MTQ4Mjc2NXww&ixlib=rb-4.1.0&q=85')`,
          }}
        />
        <div className="absolute inset-0 bg-gradient-to-l from-nebrya-bg via-nebrya-bg/80 to-transparent" />
        <div className="absolute inset-0 bg-gradient-to-t from-nebrya-bg via-transparent to-transparent" />
        
        {/* Decorative glow */}
        <div className="absolute top-1/3 left-1/4 w-96 h-96 bg-nebrya-secondary/20 rounded-full blur-3xl" />
        <div className="absolute bottom-1/3 left-1/3 w-64 h-64 bg-nebrya-primary/10 rounded-full blur-3xl" />
      </div>

      {/* Right side - Form */}
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="w-full max-w-md space-y-8 animate-fade-in">
          {/* Logo */}
          <div className="text-center">
            <div className="flex items-center justify-center gap-3 mb-6">
              <div className="w-12 h-12 rounded-xl bg-nebrya-secondary/20 flex items-center justify-center">
                <Zap className="w-7 h-7 text-nebrya-secondary" />
              </div>
              <h1 className="text-3xl font-heading font-black text-white">
                Dossiers Nébrya
              </h1>
            </div>
            <p className="text-nebrya-text-secondary">
              Créez votre compte pour démarrer la production
            </p>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-6">
            <div className="space-y-4">
              <div className="form-group">
                <Label htmlFor="name" className="form-label">
                  Nom complet
                </Label>
                <Input
                  id="name"
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Votre nom"
                  required
                  data-testid="register-name-input"
                  className="nebrya-input w-full"
                />
              </div>

              <div className="form-group">
                <Label htmlFor="email" className="form-label">
                  Adresse email
                </Label>
                <Input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="votre@email.com"
                  required
                  data-testid="register-email-input"
                  className="nebrya-input w-full"
                />
              </div>

              <div className="form-group">
                <Label htmlFor="password" className="form-label">
                  Mot de passe
                </Label>
                <div className="relative">
                  <Input
                    id="password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Minimum 6 caractères"
                    required
                    data-testid="register-password-input"
                    className="nebrya-input w-full pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-nebrya-text-muted hover:text-white transition-colors"
                    data-testid="toggle-password-btn"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <div className="form-group">
                <Label htmlFor="confirmPassword" className="form-label">
                  Confirmer le mot de passe
                </Label>
                <Input
                  id="confirmPassword"
                  type={showPassword ? 'text' : 'password'}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  placeholder="Confirmez votre mot de passe"
                  required
                  data-testid="register-confirm-password-input"
                  className="nebrya-input w-full"
                />
              </div>
            </div>

            <Button
              type="submit"
              disabled={loading}
              data-testid="register-submit-btn"
              className="w-full bg-nebrya-secondary hover:bg-nebrya-secondary-hover text-white font-bold h-12 text-base shadow-glow-pink transition-all hover:scale-105 active:scale-95"
            >
              {loading ? (
                <>
                  <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                  Création...
                </>
              ) : (
                'Créer mon compte'
              )}
            </Button>
          </form>

          {/* Login link */}
          <p className="text-center text-nebrya-text-secondary">
            Déjà un compte ?{' '}
            <Link
              to="/login"
              className="text-nebrya-secondary hover:text-nebrya-secondary-hover font-medium transition-colors"
              data-testid="login-link"
            >
              Se connecter
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};

export default Register;
