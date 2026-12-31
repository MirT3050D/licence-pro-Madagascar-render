<template>
  <div class="profile-view">
    <!-- Skeleton Loading State -->
    <div v-if="loading" class="profile-content" aria-busy="true" aria-label="Chargement du profil">
      <div class="profile-grid">
        <div class="card account-card">
          <div class="account-header">
            <span class="skeleton-bar" style="width: 64px; height: 64px; border-radius: 50%; flex-shrink: 0;"></span>
            <div style="flex: 1; display: flex; flex-direction: column; gap: 0.45rem;">
              <span class="skeleton-bar" style="width: 58%; height: 18px;"></span>
              <span class="skeleton-bar" style="width: 42%; height: 20px; border-radius: 9999px;"></span>
            </div>
          </div>
          <div class="contact-list">
            <span class="skeleton-bar" style="width: 82%; height: 14px;"></span>
            <span class="skeleton-bar" style="width: 65%; height: 14px;"></span>
          </div>
          <div class="account-actions">
            <span class="skeleton-bar" style="width: 140px; height: 32px; border-radius: 8px;"></span>
            <span class="skeleton-bar" style="width: 165px; height: 32px; border-radius: 8px;"></span>
          </div>
        </div>

        <div class="card summary-card">
          <span class="skeleton-bar" style="width: 50%; height: 16px;"></span>
          <div class="summary-tiles">
            <span v-for="n in 3" :key="n" class="skeleton-bar" style="height: 68px; border-radius: 10px;"></span>
          </div>
        </div>
      </div>

      <div class="card p-0">
        <div class="card-header-bar">
          <span class="skeleton-bar" style="width: 180px; height: 16px;"></span>
        </div>
        <div style="padding: 1rem 1.25rem; display: flex; flex-direction: column; gap: 0.7rem;">
          <span v-for="n in 4" :key="n" class="skeleton-bar" style="width: 100%; height: 24px;"></span>
        </div>
      </div>
    </div>

    <div v-else class="profile-content animate-fade">
      <!-- Top Balanced 2-Column Grid -->
      <div class="profile-grid">
        <!-- Left: Compte Administrateur -->
        <div class="card account-card">
          <div class="card-section-header">
            <span class="section-eyebrow">Compte Administrateur</span>
          </div>

          <div class="account-header">
            <div class="avatar-large">
              {{ userInitials }}
            </div>
            <div class="user-main-info">
              <h2>{{ fullName }}</h2>
              <span v-if="SOLO_MODE" class="badge badge-primary">
                <ShieldCheck :size="12" />
                <span>Fondateur · Accès complet</span>
              </span>
              <span v-else class="role-pill">
                <ShieldCheck :size="13" />
                <span>{{ profileData?.user?.role?.label || 'Utilisateur' }}</span>
              </span>
            </div>
          </div>

          <div class="contact-list">
            <div class="contact-row">
              <span class="contact-label">
                <Mail :size="14" class="text-muted" />
                <span>Email</span>
              </span>
              <span class="contact-value font-mono">{{ profileData?.user?.email || '—' }}</span>
            </div>
            <div class="contact-row">
              <span class="contact-label">
                <Phone :size="14" class="text-muted" />
                <span>Téléphone</span>
              </span>
              <span class="contact-value">{{ profileData?.user?.numero || 'Non renseigné' }}</span>
            </div>
          </div>

          <div class="account-actions">
            <button type="button" class="btn btn-primary btn-sm" @click="openEditProfileModal">
              <Pencil :size="13" />
              <span>Modifier mon profil</span>
            </button>
            <button type="button" class="btn btn-secondary btn-sm" @click="openPasswordModal">
              <KeyRound :size="13" />
              <span>Changer mot de passe</span>
            </button>
          </div>
        </div>

        <!-- Right (Solo): Résumé d'activité (Global) -->
        <div v-if="SOLO_MODE" class="card summary-card">
          <div class="summary-header">
            <div class="summary-title-group">
              <span class="section-eyebrow">Résumé d'activité</span>
              <span class="summary-subtitle">Global</span>
            </div>
            <span class="badge badge-success">
              <Database :size="12" />
              <span>Mode local SQLite</span>
            </span>
          </div>

          <div class="summary-tiles">
            <div class="stat-tile">
              <div class="stat-tile-top">
                <span class="stat-tile-label">Chiffre d'affaires cumulé</span>
                <TrendingUp :size="14" class="text-emerald" />
              </div>
              <span class="stat-tile-value money text-emerald">
                {{ formatAriary(profileData?.statistiques?.chiffre_affaires || 0) }}
              </span>
            </div>

            <div class="stat-tile">
              <div class="stat-tile-top">
                <span class="stat-tile-label">Total ventes</span>
                <ShoppingCart :size="14" class="text-primary" />
              </div>
              <span class="stat-tile-value tabular-nums">
                {{ formatNumber(profileData?.statistiques?.total_ventes || 0) }}
              </span>
            </div>

            <div class="stat-tile">
              <div class="stat-tile-top">
                <span class="stat-tile-label">Clients enregistrés</span>
                <Users :size="14" class="text-amber" />
              </div>
              <span class="stat-tile-value tabular-nums">
                {{ formatNumber(profileData?.statistiques?.total_clients || 0) }}
              </span>
            </div>
          </div>

          <div v-if="isSuperAdmin" class="backup-status-bar">
            <div class="backup-status-info">
              <HardDriveDownload :size="14" class="text-primary flex-shrink-0" />
              <div class="backup-status-text">
                <span v-if="backupStatus?.last_backup" class="backup-status-primary">
                  Dernière sauvegarde : <strong class="tabular-nums">{{ formatBackupDate(backupStatus.last_backup.created_at) }}</strong>
                  <span class="backup-count-pill tabular-nums">
                    {{ backupStatus.backup_count }} {{ backupStatus.backup_count > 1 ? 'sauvegardes' : 'sauvegarde' }}
                  </span>
                </span>
                <span v-else class="backup-status-empty">
                  Aucune sauvegarde créée
                </span>
              </div>
            </div>
            <button
              type="button"
              class="btn btn-secondary btn-xs"
              :disabled="isBackingUp"
              @click="triggerBackup"
            >
              <RefreshCw v-if="isBackingUp" :size="12" class="spin-icon" />
              <HardDriveDownload v-else :size="12" />
              <span>{{ isBackingUp ? 'Sauvegarde...' : 'Sauvegarder maintenant' }}</span>
            </button>
          </div>
        </div>

        <!-- Right (Multi-user only): Habilitation & Permissions -->
        <div v-else class="card balance-card">
          <div class="balance-header">
            <span class="section-eyebrow">Habilitation &amp; Permissions</span>
            <Award :size="20" class="text-amber" />
          </div>

          <div class="points-hero">
            <span class="points-number tabular-nums">{{ profileData?.user?.role?.point || 0 }}</span>
            <span class="points-unit">Points d'accès</span>
          </div>

          <p class="balance-desc">
            <span v-if="(profileData?.user?.role?.point || 0) >= 50" class="text-primary font-semibold">
              Niveau 50 (Administrateur) : gestion totale, validation des comptes et enregistrement exclusif des ventes.
            </span>
            <span v-else class="text-secondary">
              Niveau 10 (Media Buyer) : consultation de son tableau de bord et suivi de ses ventes associées.
            </span>
          </p>

          <div class="stats-pills">
            <div class="stat-tile">
              <span class="stat-tile-label">Ventes associées</span>
              <span class="stat-tile-value tabular-nums">{{ formatNumber(profileData?.statistiques?.total_ventes || 0) }}</span>
            </div>
            <div class="stat-tile">
              <span class="stat-tile-label">Chiffre d'affaires</span>
              <span class="stat-tile-value money text-emerald">{{ formatAriary(profileData?.statistiques?.chiffre_affaires || 0) }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Admin Team Management (Hidden in SOLO_MODE) -->
      <div v-if="!SOLO_MODE && isSuperAdmin" class="card p-0 admin-users-card">
        <div class="card-header-bar flex-between">
          <div>
            <h3>Gestion de l'Équipe &amp; Validation des Vendeurs</h3>
            <span class="text-xs text-muted">Validez les nouveaux inscrits et gérez les accès de votre équipe.</span>
          </div>
          <button type="button" class="btn btn-secondary btn-sm" :disabled="loadingUsers" @click="loadUsers">
            <RefreshCw :size="13" :class="{ 'spin-icon': loadingUsers }" />
            <span>Actualiser</span>
          </button>
        </div>

        <div class="table-container table-flush">
          <table class="data-table">
            <thead>
              <tr>
                <th>Utilisateur / Vendeur</th>
                <th>Coordonnées</th>
                <th>Rôle</th>
                <th>Statut d'accès</th>
                <th class="text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="u in usersList" :key="u.id">
                <td>
                  <div class="font-semibold">{{ u.prenom }} {{ u.nom }}</div>
                  <div class="text-xs text-muted">Inscrit le {{ formatDate(u.created_at) }}</div>
                </td>
                <td>
                  <div class="font-mono text-xs">{{ u.email }}</div>
                  <div class="text-xs text-muted">{{ u.numero || 'Non renseigné' }}</div>
                </td>
                <td>
                  <div v-if="u.id !== profileData?.user?.id" class="role-selector-wrap">
                    <select
                      :id="`user-role-${u.id}`"
                      :name="`user_role_${u.id}`"
                      :value="u.role?.id"
                      class="form-select role-select"
                      :class="u.role?.nom === 'admin' ? 'role-select-admin' : 'role-select-buyer'"
                      :disabled="updatingRoleId === u.id"
                      title="Modifier le rôle et les permissions"
                      @change="requestRoleChange(u, $event)"
                    >
                      <option v-for="r in availableRoles" :key="r.id" :value="r.id">
                        {{ r.label }} ({{ r.point }} pts)
                      </option>
                    </select>
                    <RefreshCw v-if="updatingRoleId === u.id" :size="12" class="spin-icon text-primary" />
                  </div>
                  <span v-else class="badge badge-primary">
                    {{ u.role?.label }} ({{ u.role?.point || 0 }} pts)
                  </span>
                </td>
                <td>
                  <span v-if="u.is_active" class="badge badge-success">
                    <CheckCircle2 :size="12" />
                    <span>Actif</span>
                  </span>
                  <span v-else class="badge badge-warning">
                    <Clock :size="12" />
                    <span>En attente</span>
                  </span>
                </td>
                <td class="text-right">
                  <button
                    v-if="u.id !== profileData?.user?.id"
                    type="button"
                    class="btn btn-xs"
                    :class="u.is_active ? 'btn-danger' : 'btn-success'"
                    :disabled="togglingId === u.id"
                    @click="toggleUserActive(u)"
                  >
                    <span v-if="togglingId === u.id">Mise à jour...</span>
                    <span v-else-if="!u.is_active">Valider &amp; Activer</span>
                    <span v-else>Suspendre</span>
                  </button>
                  <span v-else class="text-xs text-muted italic">Votre compte</span>
                </td>
              </tr>
              <tr v-if="!usersList.length && !loadingUsers">
                <td colspan="5" class="text-center py-6 text-muted">
                  Aucun autre utilisateur enregistré.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Bottom Card: Activité récente (Mes 10 dernières ventes) -->
      <div class="card p-0 recent-card">
        <div class="card-header-bar flex-between">
          <div>
            <h3>Activité récente</h3>
            <span class="text-xs text-muted">Mes 10 dernières ventes enregistrées</span>
          </div>
          <router-link to="/ventes" class="btn btn-secondary btn-xs">
            <span>Voir tout</span>
            <ArrowRight :size="12" />
          </router-link>
        </div>

        <div class="table-container table-flush">
          <table class="data-table">
            <thead>
              <tr>
                <th>Réf</th>
                <th>Date</th>
                <th>Client</th>
                <th>Méthode</th>
                <th class="text-right">Total</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="vente in profileData?.ventes_recentes || []" :key="vente.id">
                <td><span class="font-mono font-semibold text-primary">#{{ vente.id }}</span></td>
                <td class="text-secondary tabular-nums">{{ formatDate(vente.date) }}</td>
                <td class="font-semibold">{{ vente.client_nom }}</td>
                <td><span class="badge badge-neutral">{{ vente.methode_paiement }}</span></td>
                <td class="text-right money font-semibold text-emerald">{{ formatAriary(vente.total) }}</td>
              </tr>
              <tr v-if="!profileData?.ventes_recentes?.length">
                <td colspan="5" class="text-center py-6 text-muted">
                  Aucune vente enregistrée pour le moment.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Modal: Modifier mon profil -->
    <BaseModal
      v-model="showEditProfileModal"
      title="Modifier mon profil"
      subtitle="Mettez à jour vos informations personnelles et coordonnées."
      size="sm"
      :persistent="savingProfile"
    >
      <form id="profile-edit-form" class="modal-form" @submit.prevent="submitProfileUpdate">
        <div v-if="profileFormError" class="error-banner" role="alert">
          <AlertCircle :size="15" class="flex-shrink-0" />
          <span>{{ profileFormError }}</span>
        </div>

        <div class="form-row-2">
          <div class="form-group mb-0">
            <label for="profile-prenom" class="form-label">Prénom *</label>
            <input
              id="profile-prenom"
              v-model="profileForm.prenom"
              name="prenom"
              type="text"
              class="form-input"
              required
              :disabled="savingProfile"
            />
          </div>

          <div class="form-group mb-0">
            <label for="profile-nom" class="form-label">Nom *</label>
            <input
              id="profile-nom"
              v-model="profileForm.nom"
              name="nom"
              type="text"
              class="form-input"
              required
              :disabled="savingProfile"
            />
          </div>
        </div>

        <div class="form-group mb-0">
          <label for="profile-email" class="form-label">Adresse email *</label>
          <input
            id="profile-email"
            v-model="profileForm.email"
            name="email"
            type="email"
            class="form-input"
            required
            :disabled="savingProfile"
          />
        </div>

        <div class="form-group mb-0">
          <label for="profile-numero" class="form-label">Téléphone</label>
          <input
            id="profile-numero"
            v-model="profileForm.numero"
            name="numero"
            type="text"
            class="form-input"
            placeholder="Ex: 034 XX XXX XX"
            :disabled="savingProfile"
          />
        </div>
      </form>

      <template #footer>
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="savingProfile"
          @click="showEditProfileModal = false"
        >
          Annuler
        </button>
        <button
          type="submit"
          form="profile-edit-form"
          class="btn btn-primary"
          :disabled="savingProfile"
        >
          <RefreshCw v-if="savingProfile" :size="14" class="spin-icon" />
          <span>Enregistrer</span>
        </button>
      </template>
    </BaseModal>

    <!-- Modal: Changer mot de passe -->
    <BaseModal
      v-model="showPasswordModal"
      title="Changer le mot de passe"
      subtitle="Utilisez au moins 6 caractères pour sécuriser votre compte."
      size="sm"
      :persistent="savingPassword"
    >
      <form id="profile-password-form" class="modal-form" @submit.prevent="submitPasswordUpdate">
        <div v-if="passwordFormError" class="error-banner" role="alert">
          <AlertCircle :size="15" class="flex-shrink-0" />
          <span>{{ passwordFormError }}</span>
        </div>

        <div class="form-group mb-0">
          <label for="pwd-old" class="form-label">Mot de passe actuel *</label>
          <input
            id="pwd-old"
            v-model="passwordForm.old_password"
            name="old_password"
            type="password"
            class="form-input"
            autocomplete="current-password"
            required
            :disabled="savingPassword"
          />
        </div>

        <div class="form-group mb-0">
          <label for="pwd-new" class="form-label">Nouveau mot de passe *</label>
          <input
            id="pwd-new"
            v-model="passwordForm.new_password"
            name="new_password"
            type="password"
            class="form-input"
            autocomplete="new-password"
            minlength="6"
            required
            :disabled="savingPassword"
          />
        </div>

        <div class="form-group mb-0">
          <label for="pwd-confirm" class="form-label">Confirmer le nouveau mot de passe *</label>
          <input
            id="pwd-confirm"
            v-model="passwordForm.confirm_password"
            name="confirm_password"
            type="password"
            class="form-input"
            autocomplete="new-password"
            minlength="6"
            required
            :disabled="savingPassword"
          />
        </div>
      </form>

      <template #footer>
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="savingPassword"
          @click="showPasswordModal = false"
        >
          Annuler
        </button>
        <button
          type="submit"
          form="profile-password-form"
          class="btn btn-primary"
          :disabled="savingPassword"
        >
          <RefreshCw v-if="savingPassword" :size="14" class="spin-icon" />
          <span>Mettre à jour</span>
        </button>
      </template>
    </BaseModal>

    <!-- ConfirmDialog: Role change (Multi-user mode only) -->
    <ConfirmDialog
      v-model="showRoleConfirm"
      title="Modifier le rôle ?"
      :message="roleConfirmMessage"
      confirm-text="Confirmer le changement"
      cancel-text="Annuler"
      variant="primary"
      :loading="Boolean(updatingRoleId)"
      @confirm="executeRoleChange"
      @cancel="cancelRoleChange"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import {
  ShieldCheck,
  Mail,
  Phone,
  Award,
  RefreshCw,
  CheckCircle2,
  Clock,
  Pencil,
  KeyRound,
  Database,
  HardDriveDownload,
  ShoppingCart,
  TrendingUp,
  Users,
  ArrowRight,
  AlertCircle,
} from '@lucide/vue'
import { SOLO_MODE } from '../config'
import { formatAriary, formatNumber } from '../utils/formatters'
import { useAuth } from '../composables/useAuth'
import { useToast } from '../composables/useToast'
import apiClient from '../api/client'
import BaseModal from '../components/BaseModal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'

const { fetchProfile, isSuperAdmin } = useAuth()
const toast = useToast()

const loading = ref(false)
const profileData = ref(null)

// Local SQLite backup status
const backupStatus = ref(null)
const isBackingUp = ref(false)

// Profile edit modal
const showEditProfileModal = ref(false)
const savingProfile = ref(false)
const profileFormError = ref('')
const profileForm = ref({
  prenom: '',
  nom: '',
  email: '',
  numero: '',
})

// Password edit modal
const showPasswordModal = ref(false)
const savingPassword = ref(false)
const passwordFormError = ref('')
const passwordForm = ref({
  old_password: '',
  new_password: '',
  confirm_password: '',
})

// Multi-user team management state
const usersList = ref([])
const availableRoles = ref([])
const loadingUsers = ref(false)
const togglingId = ref(null)
const updatingRoleId = ref(null)
const showRoleConfirm = ref(false)
const pendingRoleChange = ref(null)

const fullName = computed(() => {
  const u = profileData.value?.user
  if (!u) return 'Administrateur'
  const joined = `${u.prenom || ''} ${u.nom || ''}`.trim()
  return joined || u.email || 'Administrateur'
})

const userInitials = computed(() => {
  const u = profileData.value?.user
  if (!u) return 'LP'
  const p = u.prenom ? u.prenom[0].toUpperCase() : ''
  const n = u.nom ? u.nom[0].toUpperCase() : ''
  return p + n || 'LP'
})

const roleConfirmMessage = computed(() => {
  if (!pendingRoleChange.value) return ''
  const { userItem, roleLabel } = pendingRoleChange.value
  return `Confirmez-vous le passage de ${userItem.prenom} ${userItem.nom} au rôle « ${roleLabel} » ?`
})

async function loadProfileData() {
  loading.value = true
  try {
    profileData.value = await fetchProfile()
  } finally {
    loading.value = false
  }
}

function openEditProfileModal() {
  const u = profileData.value?.user || {}
  profileForm.value = {
    prenom: u.prenom || '',
    nom: u.nom || '',
    email: u.email || '',
    numero: u.numero || '',
  }
  profileFormError.value = ''
  showEditProfileModal.value = true
}

async function submitProfileUpdate() {
  profileFormError.value = ''
  const payload = {
    prenom: profileForm.value.prenom.trim(),
    nom: profileForm.value.nom.trim(),
    email: profileForm.value.email.trim(),
    numero: profileForm.value.numero.trim(),
  }

  if (!payload.prenom || !payload.nom || !payload.email) {
    profileFormError.value = 'Le prénom, le nom et l’adresse email sont obligatoires.'
    return
  }

  savingProfile.value = true
  try {
    await apiClient.patch('/auth/profile/', payload)
    profileData.value = await fetchProfile()
    showEditProfileModal.value = false
    toast.success('Profil mis à jour avec succès.')
  } catch (err) {
    profileFormError.value =
      err.response?.data?.error ||
      err.response?.data?.detail ||
      'Impossible de mettre à jour le profil.'
  } finally {
    savingProfile.value = false
  }
}

function openPasswordModal() {
  passwordForm.value = {
    old_password: '',
    new_password: '',
    confirm_password: '',
  }
  passwordFormError.value = ''
  showPasswordModal.value = true
}

async function submitPasswordUpdate() {
  passwordFormError.value = ''
  const { old_password, new_password, confirm_password } = passwordForm.value

  if (!old_password) {
    passwordFormError.value = 'Veuillez saisir votre mot de passe actuel.'
    return
  }
  if (!new_password || new_password.length < 6) {
    passwordFormError.value = 'Le nouveau mot de passe doit comporter au moins 6 caractères.'
    return
  }
  if (new_password !== confirm_password) {
    passwordFormError.value = 'La confirmation ne correspond pas au nouveau mot de passe.'
    return
  }

  savingPassword.value = true
  try {
    await apiClient.patch('/auth/profile/', {
      old_password,
      new_password,
    })
    profileData.value = await fetchProfile()
    showPasswordModal.value = false
    toast.success('Mot de passe mis à jour avec succès.')
  } catch (err) {
    passwordFormError.value =
      err.response?.data?.error ||
      err.response?.data?.detail ||
      'Impossible de modifier le mot de passe.'
  } finally {
    savingPassword.value = false
  }
}

// Multi-user helpers (used only when !SOLO_MODE)
async function loadRoles() {
  try {
    const res = await apiClient.get('/auth/roles/')
    availableRoles.value = res.data?.results ?? res.data ?? []
  } catch (err) {
    toast.error(err.response?.data?.error || 'Impossible de charger la liste des rôles.')
  }
}

async function loadUsers() {
  if (SOLO_MODE || !isSuperAdmin.value) return
  loadingUsers.value = true
  try {
    const res = await apiClient.get('/auth/users/')
    usersList.value = res.data?.results ?? res.data ?? []
  } catch (err) {
    toast.error(err.response?.data?.error || 'Impossible de charger les utilisateurs.')
  } finally {
    loadingUsers.value = false
  }
}

function requestRoleChange(userItem, event) {
  const newRoleId = event.target.value
  // Reset native select immediately until confirmed
  event.target.value = String(userItem.role?.id ?? '')
  if (!newRoleId || Number(newRoleId) === userItem.role?.id) return

  const roleObj = availableRoles.value.find((r) => String(r.id) === String(newRoleId))
  pendingRoleChange.value = {
    userItem,
    newRoleId: Number(newRoleId),
    roleLabel: roleObj ? `${roleObj.label} (${roleObj.point} pts)` : 'ce rôle',
  }
  showRoleConfirm.value = true
}

function cancelRoleChange() {
  pendingRoleChange.value = null
}

async function executeRoleChange() {
  if (!pendingRoleChange.value) return
  const { userItem, newRoleId } = pendingRoleChange.value
  updatingRoleId.value = userItem.id

  try {
    const res = await apiClient.post(`/auth/users/${userItem.id}/change-role/`, {
      role_id: newRoleId,
    })
    userItem.role = res.data.user.role
    toast.success(res.data.message || 'Rôle mis à jour avec succès.')
    showRoleConfirm.value = false
    pendingRoleChange.value = null
  } catch (err) {
    toast.error(err.response?.data?.error || 'Erreur lors du changement de rôle.')
  } finally {
    updatingRoleId.value = null
  }
}

async function toggleUserActive(userItem) {
  togglingId.value = userItem.id
  try {
    const res = await apiClient.post(`/auth/users/${userItem.id}/toggle_active/`)
    userItem.is_active = res.data.is_active
    toast.success(res.data.message || 'Statut utilisateur mis à jour.')
  } catch (err) {
    toast.error(err.response?.data?.error || "Erreur lors de la mise à jour de l'utilisateur.")
  } finally {
    togglingId.value = null
  }
}

async function loadBackupStatus() {
  if (!isSuperAdmin.value) return
  try {
    const res = await apiClient.get('/backup-db/')
    backupStatus.value = res.data
  } catch {
    backupStatus.value = null
  }
}

function formatBackupDate(dateStr) {
  if (!dateStr) return '—'
  const d = new Date(dateStr)
  if (Number.isNaN(d.getTime())) return '—'
  const day = String(d.getDate()).padStart(2, '0')
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const hours = String(d.getHours()).padStart(2, '0')
  const minutes = String(d.getMinutes()).padStart(2, '0')
  return `${day}/${month} ${hours}:${minutes}`
}

function formatBackupSize(bytes) {
  const num = Number(bytes)
  if (!Number.isFinite(num) || num < 0) return ''
  if (num >= 1024 * 1024) {
    return `${(num / (1024 * 1024)).toFixed(2).replace('.', ',')} Mo`
  }
  return `${(num / 1024).toFixed(1).replace('.', ',')} Ko`
}

async function triggerBackup() {
  if (isBackingUp.value) return
  isBackingUp.value = true
  try {
    const res = await apiClient.post('/backup-db/')
    const filename = res.data?.filename || 'sauvegarde.sqlite3'
    const sizeLabel = formatBackupSize(res.data?.size_bytes)
    toast.success(
      sizeLabel
        ? `Sauvegarde créée : ${filename} (${sizeLabel})`
        : `Sauvegarde créée : ${filename}`
    )
    window.dispatchEvent(new CustomEvent('database-backed-up', { detail: res.data }))
  } catch (err) {
    toast.error(
      err.response?.data?.error ||
      err.response?.data?.message ||
      'Échec de la sauvegarde locale SQLite.'
    )
  } finally {
    isBackingUp.value = false
  }
}

function handleDatabaseBackedUp() {
  loadBackupStatus()
}

function formatDate(dateStr) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleString('fr-FR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

onMounted(async () => {
  window.addEventListener('database-backed-up', handleDatabaseBackedUp)
  await loadProfileData()
  if (isSuperAdmin.value) {
    loadBackupStatus()
  }
  if (!SOLO_MODE && isSuperAdmin.value) {
    loadRoles()
    loadUsers()
  }
})

onUnmounted(() => {
  window.removeEventListener('database-backed-up', handleDatabaseBackedUp)
})
</script>

<style scoped>
.profile-view {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.profile-content {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.profile-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.25rem;
  align-items: stretch;
}

@media (max-width: 960px) {
  .profile-grid {
    grid-template-columns: 1fr;
  }
}

.section-eyebrow {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}

/* Left Card: Compte Administrateur */
.account-card {
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
  padding: 1.35rem 1.5rem;
}

.card-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.account-header {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.avatar-large {
  width: 64px;
  height: 64px;
  border-radius: var(--radius-full);
  background: var(--primary-soft);
  border: 1.5px solid var(--primary-border);
  color: var(--primary-hover);
  font-size: 1.4rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.user-main-info {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.4rem;
  min-width: 0;
}

.user-main-info h2 {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  line-height: 1.25;
}

.role-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
  padding: 0.22rem 0.65rem;
  border-radius: var(--radius-full);
  font-size: 0.72rem;
  font-weight: 600;
}

.contact-list {
  display: flex;
  flex-direction: column;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.contact-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.65rem 0.9rem;
  font-size: 0.84rem;
}

.contact-row + .contact-row {
  border-top: 1px solid var(--border-subtle);
}

.contact-label {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  color: var(--text-secondary);
  font-size: 0.78rem;
  flex-shrink: 0;
}

.contact-value {
  color: var(--text-main);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.account-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-top: auto;
}

/* Right Card: Résumé d'activité (Solo) */
.summary-card {
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
  padding: 1.35rem 1.5rem;
}

.summary-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.summary-title-group {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
}

.summary-subtitle {
  font-size: 0.76rem;
  color: var(--text-secondary);
}

.summary-tiles {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.85rem;
  flex: 1;
}

.summary-tiles .stat-tile:first-child {
  grid-column: 1 / -1;
}

@media (max-width: 480px) {
  .summary-tiles {
    grid-template-columns: 1fr;
  }
  .summary-tiles .stat-tile:first-child {
    grid-column: auto;
  }
}

.stat-tile {
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 0.9rem 1rem;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0.35rem;
  min-width: 0;
}

.stat-tile-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.stat-tile-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
}

.stat-tile-value {
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.2;
}

.backup-status-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  padding: 0.65rem 0.9rem;
  border-radius: var(--radius-sm);
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
}

.backup-status-info {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}

.backup-status-text {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.45rem;
  font-size: 0.78rem;
  color: var(--text-secondary);
}

.backup-status-primary strong {
  color: var(--text-main);
  font-weight: 600;
}

.backup-status-empty {
  color: var(--text-muted);
}

.backup-count-pill {
  display: inline-flex;
  align-items: center;
  margin-left: 0.35rem;
  padding: 0.08rem 0.45rem;
  border-radius: var(--radius-full);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  font-size: 0.7rem;
  font-weight: 600;
}

/* Multi-user Balance Card */
.balance-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.35rem 1.5rem;
}

.balance-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.points-hero {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
}

.points-number {
  font-size: 2.75rem;
  font-weight: 800;
  line-height: 1;
  color: var(--amber-text);
}

.points-unit {
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.balance-desc {
  font-size: 0.82rem;
  color: var(--text-secondary);
  line-height: 1.5;
  margin: 0;
}

.stats-pills {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.85rem;
}

/* Tables */
.card-header-bar {
  padding: 1rem 1.25rem;
  border-bottom: 1px solid var(--border-subtle);
}

.card-header-bar h3 {
  font-size: 0.98rem;
  font-weight: 700;
  margin: 0;
}

.flex-between {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.table-flush {
  border: none;
  border-radius: 0 0 var(--radius-lg) var(--radius-lg);
}

.admin-users-card {
  border-color: var(--primary-border);
}

.role-selector-wrap {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
}

.role-select {
  min-height: 30px;
  padding: 0.25rem 0.6rem;
  font-size: 0.76rem;
  font-weight: 600;
}

.role-select-admin {
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.role-select-buyer {
  border-color: var(--emerald-border);
  color: var(--emerald-text);
}

/* Modal Forms */
.modal-form {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.form-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
}

@media (max-width: 480px) {
  .form-row-2 {
    grid-template-columns: 1fr;
  }
}

.mb-0 {
  margin-bottom: 0;
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: var(--rose-soft);
  border: 1px solid var(--rose-border);
  color: var(--rose-text);
  padding: 0.65rem 0.85rem;
  border-radius: var(--radius-sm);
  font-size: 0.82rem;
}
</style>
