<template>
  <div class="login-page">
    <div class="login-container">
      <div class="login-card">
        <!-- Logo & Header -->
        <div class="brand-header">
          <div class="logo-box">
            <img src="/logo.png" alt="Licence Pro Madagascar" class="login-logo-img" />
          </div>
          <h1>Licence Pro Madagascar</h1>
          <p class="brand-tag">Espace de gestion · Licences logicielles</p>
        </div>

        <!-- Mode Tabs: hidden in SOLO_MODE -->
        <div v-if="!SOLO_MODE" class="auth-tabs">
          <button
            type="button"
            class="tab-btn"
            :class="{ active: !isRegisterMode }"
            @click="switchMode(false)"
          >
            Se connecter
          </button>
          <button
            type="button"
            class="tab-btn"
            :class="{ active: isRegisterMode }"
            @click="switchMode(true)"
          >
            Créer un compte
          </button>
        </div>

        <!-- Error banner -->
        <div v-if="errorMessage" class="error-banner" role="alert">
          <AlertCircle :size="16" class="flex-shrink-0" />
          <span>{{ errorMessage }}</span>
        </div>

        <!-- Success banner -->
        <div v-if="successMessage" class="success-banner" role="status">
          <CheckCircle2 :size="16" class="flex-shrink-0" />
          <span>{{ successMessage }}</span>
        </div>

        <!-- 1. LOGIN FORM -->
        <form v-if="!isRegisterMode || SOLO_MODE" @submit.prevent="handleLogin" class="login-form">
          <div class="form-group">
            <label for="login-email" class="form-label">Adresse Email</label>
            <div class="input-with-icon">
              <Mail :size="16" class="input-icon" aria-hidden="true" />
              <input
                id="login-email"
                name="email"
                v-model="loginEmail"
                type="email"
                required
                autocomplete="email"
                class="form-input"
                placeholder="votre.email@licencepro.mg"
              />
            </div>
          </div>

          <div class="form-group">
            <label for="login-password" class="form-label">Mot de passe</label>
            <div class="input-with-icon">
              <Lock :size="16" class="input-icon" aria-hidden="true" />
              <input
                id="login-password"
                name="password"
                v-model="loginPassword"
                :type="showPassword ? 'text' : 'password'"
                required
                autocomplete="current-password"
                class="form-input"
                placeholder="••••••••••••"
              />
              <button
                type="button"
                class="btn-eye"
                :aria-label="showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'"
                title="Afficher/masquer le mot de passe"
                @click="showPassword = !showPassword"
              >
                <Eye :size="15" v-if="!showPassword" />
                <EyeOff :size="15" v-else />
              </button>
            </div>
          </div>

          <button type="submit" class="btn btn-primary btn-submit" :disabled="loading">
            <span v-if="loading">Connexion en cours...</span>
            <span v-else>Se connecter</span>
            <ArrowRight :size="16" v-if="!loading" />
          </button>

          <div v-if="!SOLO_MODE" class="switch-helper">
            <span>Pas encore de compte ?</span>
            <button type="button" @click="switchMode(true)" class="link-switch">Créer un compte</button>
          </div>
        </form>

        <!-- 2. REGISTRATION FORM (hidden in SOLO_MODE) -->
        <form v-else @submit.prevent="handleRegister" class="login-form">
          <div class="form-row">
            <div class="form-group">
              <label for="reg-prenom" class="form-label">Prénom</label>
              <div class="input-with-icon">
                <User :size="16" class="input-icon" aria-hidden="true" />
                <input
                  id="reg-prenom"
                  name="prenom"
                  v-model="regPrenom"
                  type="text"
                  required
                  autocomplete="given-name"
                  class="form-input"
                  placeholder="Jean"
                />
              </div>
            </div>

            <div class="form-group">
              <label for="reg-nom" class="form-label">Nom</label>
              <div class="input-with-icon">
                <UserCheck :size="16" class="input-icon" aria-hidden="true" />
                <input
                  id="reg-nom"
                  name="nom"
                  v-model="regNom"
                  type="text"
                  required
                  autocomplete="family-name"
                  class="form-input"
                  placeholder="Rakoto"
                />
              </div>
            </div>
          </div>

          <div class="form-group">
            <label for="reg-numero" class="form-label">Numéro de téléphone</label>
            <div class="input-with-icon">
              <Phone :size="16" class="input-icon" aria-hidden="true" />
              <input
                id="reg-numero"
                name="numero"
                v-model="regNumero"
                type="tel"
                autocomplete="tel"
                class="form-input"
                placeholder="034 00 000 00"
              />
            </div>
          </div>

          <div class="form-group">
            <label for="reg-email" class="form-label">Adresse Email</label>
            <div class="input-with-icon">
              <Mail :size="16" class="input-icon" aria-hidden="true" />
              <input
                id="reg-email"
                name="email"
                v-model="regEmail"
                type="email"
                required
                autocomplete="email"
                class="form-input"
                placeholder="nom@entreprise.mg"
              />
            </div>
          </div>

          <!-- Notice de validation Vendeur -->
          <div class="registration-security-box">
            <div class="security-badge-header">
              <ShieldCheck :size="15" class="text-primary" aria-hidden="true" />
              <strong>Compte Vendeur & Commercial</strong>
            </div>
            <p class="security-badge-text">
              Pour des raisons de sécurité, votre compte sera activé par l'Administrateur avant de pouvoir accéder à l'application.
            </p>
          </div>

          <div class="form-group">
            <label for="reg-password" class="form-label">Mot de passe (min. 6 caractères)</label>
            <div class="input-with-icon">
              <Lock :size="16" class="input-icon" aria-hidden="true" />
              <input
                id="reg-password"
                name="password"
                v-model="regPassword"
                :type="showPassword ? 'text' : 'password'"
                required
                minlength="6"
                autocomplete="new-password"
                class="form-input"
                placeholder="••••••••••••"
              />
              <button
                type="button"
                class="btn-eye"
                :aria-label="showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'"
                title="Afficher/masquer le mot de passe"
                @click="showPassword = !showPassword"
              >
                <Eye :size="15" v-if="!showPassword" />
                <EyeOff :size="15" v-else />
              </button>
            </div>
          </div>

          <div class="form-group">
            <label for="reg-password-confirm" class="form-label">Confirmer le mot de passe</label>
            <div class="input-with-icon">
              <Lock :size="16" class="input-icon" aria-hidden="true" />
              <input
                id="reg-password-confirm"
                name="password_confirm"
                v-model="regPasswordConfirm"
                :type="showPassword ? 'text' : 'password'"
                required
                minlength="6"
                autocomplete="new-password"
                class="form-input"
                placeholder="••••••••••••"
              />
            </div>
          </div>

          <button type="submit" class="btn btn-primary btn-submit" :disabled="loading">
            <span v-if="loading">Création du compte...</span>
            <span v-else>Créer mon compte</span>
            <ArrowRight :size="16" v-if="!loading" />
          </button>

          <div class="switch-helper">
            <span>Vous avez déjà un compte ?</span>
            <button type="button" @click="switchMode(false)" class="link-switch">Se connecter</button>
          </div>
        </form>

        <!-- Footer -->
        <div class="login-footer-notice">
          <div class="security-badge">
            <ShieldCheck :size="13" class="text-primary" aria-hidden="true" />
            <span>Authentification sécurisée JWT</span>
          </div>
          <p class="copyright">© Licence Pro Madagascar</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Mail,
  Lock,
  User,
  UserCheck,
  Phone,
  ArrowRight,
  AlertCircle,
  CheckCircle2,
  Eye,
  EyeOff,
  ShieldCheck
} from '@lucide/vue'
import { SOLO_MODE } from '../config'
import { useAuth } from '../composables/useAuth'
import { useToast } from '../composables/useToast'

const router = useRouter()
const { login, register } = useAuth()
const toast = useToast()

const isRegisterMode = ref(false)
const showPassword = ref(false)
const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')

// Login fields
const loginEmail = ref('')
const loginPassword = ref('')

// Registration fields
const regNom = ref('')
const regPrenom = ref('')
const regNumero = ref('')
const regEmail = ref('')
const regPassword = ref('')
const regPasswordConfirm = ref('')

function switchMode(registerMode) {
  if (SOLO_MODE && registerMode) return
  isRegisterMode.value = registerMode
  errorMessage.value = ''
  successMessage.value = ''
}

async function handleLogin() {
  if (!loginEmail.value || !loginPassword.value) {
    errorMessage.value = 'Veuillez saisir votre email et votre mot de passe.'
    return
  }

  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''
  try {
    const trimmedEmail = loginEmail.value.trim().toLowerCase()
    await login(trimmedEmail, loginPassword.value)
    router.push('/')
  } catch (err) {
    const detail = err.response?.data?.detail
    if (typeof detail === 'string') {
      errorMessage.value = detail
    } else if (Array.isArray(detail)) {
      errorMessage.value = detail[0]
    } else {
      errorMessage.value = err.response?.data?.error || 'Identifiants invalides ou serveur indisponible.'
    }
    toast.error(errorMessage.value)
  } finally {
    loading.value = false
  }
}

async function handleRegister() {
  if (regPassword.value !== regPasswordConfirm.value) {
    errorMessage.value = 'Les deux mots de passe ne correspondent pas.'
    return
  }
  if (regPassword.value.length < 6) {
    errorMessage.value = 'Le mot de passe doit comporter au moins 6 caractères.'
    return
  }

  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''
  try {
    const payload = {
      nom: regNom.value.trim(),
      prenom: regPrenom.value.trim(),
      numero: regNumero.value.trim(),
      email: regEmail.value.trim().toLowerCase(),
      password: regPassword.value,
      password_confirm: regPasswordConfirm.value
    }

    const res = await register(payload)
    if (res.requires_approval) {
      successMessage.value = res.message || "Inscription enregistrée. Votre compte est en attente de validation par l'administrateur."
      regNom.value = ''
      regPrenom.value = ''
      regNumero.value = ''
      regEmail.value = ''
      regPassword.value = ''
      regPasswordConfirm.value = ''
    } else {
      successMessage.value = 'Compte initial configuré. Connexion en cours...'
      setTimeout(() => {
        router.push('/')
      }, 800)
    }
  } catch (err) {
    const status = err.response?.status
    const errData = err.response?.data
    if (status === 404) {
      errorMessage.value = "Le serveur d'API distant n'a pas encore cette mise à jour d'inscription."
    } else if (errData && typeof errData === 'object') {
      const keys = Object.keys(errData)
      if (keys.length > 0) {
        const val = errData[keys[0]]
        errorMessage.value = Array.isArray(val) ? val[0] : (typeof val === 'string' ? val : JSON.stringify(val))
      } else {
        errorMessage.value = 'Impossible de créer le compte. Vérifiez les informations saisies.'
      }
    } else {
      errorMessage.value = err.response?.data?.detail || err.message || 'Erreur réseau ou serveur inaccessible. Veuillez réessayer.'
    }
    toast.error(errorMessage.value)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--bg-app);
  padding: 1.5rem;
}

.login-container {
  width: 100%;
  max-width: 400px;
}

.login-card {
  background: var(--bg-surface-1);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-xl);
  padding: 2rem 1.75rem;
  box-shadow: var(--shadow-card);
}

.brand-header {
  text-align: center;
  margin-bottom: 1.5rem;
}

.logo-box {
  width: 64px;
  height: 64px;
  border-radius: var(--radius-lg);
  background: var(--bg-inset);
  border: 1px solid var(--border-default);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 1rem;
  padding: 0.35rem;
  overflow: hidden;
}

.login-logo-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.brand-header h1 {
  font-size: 1.35rem;
  font-weight: 700;
  letter-spacing: -0.025em;
  color: var(--text-main);
}

.brand-tag {
  color: var(--text-muted);
  font-size: 0.8rem;
  font-weight: 500;
  margin-top: 0.25rem;
}

/* Tabs switcher (multi-user mode only) */
.auth-tabs {
  display: flex;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 0.2rem;
  margin-bottom: 1.25rem;
  gap: 0.2rem;
}

.tab-btn {
  flex: 1;
  background: transparent;
  border: none;
  color: var(--text-secondary);
  padding: 0.5rem;
  font-size: 0.82rem;
  font-weight: 600;
  border-radius: var(--radius-xs);
  cursor: pointer;
  transition: background-color var(--transition-fast), color var(--transition-fast);
}

.tab-btn.active {
  background: var(--primary);
  color: var(--text-inverse);
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  background: var(--rose-soft);
  border: 1px solid var(--rose-border);
  color: var(--rose-text);
  padding: 0.65rem 0.85rem;
  border-radius: var(--radius-sm);
  margin-bottom: 1.15rem;
  font-size: 0.82rem;
}

.success-banner {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  background: var(--emerald-soft);
  border: 1px solid var(--emerald-border);
  color: var(--emerald-text);
  padding: 0.65rem 0.85rem;
  border-radius: var(--radius-sm);
  margin-bottom: 1.15rem;
  font-size: 0.82rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
}

.form-group {
  margin-bottom: 1rem;
}

.input-with-icon {
  position: relative;
  display: flex;
  align-items: center;
}

.input-icon {
  position: absolute;
  left: 0.85rem;
  color: var(--text-muted);
  pointer-events: none;
}

.input-with-icon .form-input {
  width: 100%;
  padding-left: 2.5rem;
  padding-right: 2.4rem;
}

.registration-security-box {
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  border-radius: var(--radius-sm);
  padding: 0.75rem 0.9rem;
  margin-bottom: 1rem;
}

.security-badge-header {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.8rem;
  color: var(--primary-hover);
  margin-bottom: 0.25rem;
}

.security-badge-text {
  font-size: 0.74rem;
  color: var(--text-secondary);
  line-height: 1.4;
}

.btn-eye {
  position: absolute;
  right: 0.6rem;
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 0.25rem;
  border-radius: var(--radius-xs);
  display: flex;
  align-items: center;
  justify-content: center;
}

.btn-eye:hover {
  color: var(--text-main);
  background: var(--bg-surface-2);
}

.btn-submit {
  width: 100%;
  height: 40px;
  font-size: 0.88rem;
  margin-top: 0.4rem;
}

.switch-helper {
  margin-top: 1.1rem;
  text-align: center;
  font-size: 0.8rem;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
}

.link-switch {
  background: none;
  border: none;
  color: var(--primary-hover);
  font-weight: 600;
  cursor: pointer;
  padding: 0;
  font-size: 0.8rem;
}

.link-switch:hover {
  text-decoration: underline;
}

.login-footer-notice {
  margin-top: 1.5rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.35rem;
}

.security-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.74rem;
  color: var(--text-muted);
}

.copyright {
  font-size: 0.7rem;
  color: var(--text-muted);
}
</style>
