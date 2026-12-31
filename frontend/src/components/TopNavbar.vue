<template>
  <header class="top-navbar">
    <div class="navbar-left">
      <h2 class="page-title">{{ pageTitle }}</h2>
    </div>

    <div class="navbar-right">
      <!-- Theme Mode Toggle -->
      <button
        type="button"
        class="btn-icon btn-theme-toggle"
        @click="cycleTheme"
        :title="themeTitle"
        :aria-label="themeTitle"
      >
        <Moon v-if="themeMode === 'dark'" :size="15" />
        <Sun v-else-if="themeMode === 'light'" :size="15" />
        <Monitor v-else :size="15" />
      </button>

      <!-- 1-Click Local SQLite Backup (Admin only) -->
      <button
        v-if="isSuperAdmin"
        type="button"
        class="btn-icon btn-backup"
        :disabled="isBackingUp"
        @click="triggerBackup"
        title="Sauvegarder la base locale (SQLite)"
        aria-label="Sauvegarder la base locale (SQLite)"
      >
        <Loader2 v-if="isBackingUp" :size="15" class="spin-icon" />
        <HardDriveDownload v-else :size="15" />
      </button>

      <!-- Cloud Synchronization Button -->
      <div v-if="remoteConfigured" class="sync-wrapper">
        <button
          type="button"
          class="btn-sync"
          :class="{
            'is-syncing': isSyncing,
            'sync-success': syncStatus === 'success',
            'sync-error': syncStatus === 'error'
          }"
          :disabled="isSyncing"
          @click="triggerSync"
          :title="syncTitle"
        >
          <RefreshCw :size="14" :class="{ 'spin-icon': isSyncing }" />
          <span class="sync-text">{{ isSyncing ? 'Synchronisation...' : 'Synchroniser' }}</span>
          <span class="sync-dot" :class="syncDotClass"></span>
        </button>

        <transition name="toast-fade">
          <div v-if="toastMessage" class="sync-toast" :class="toastType">
            <span>{{ toastMessage }}</span>
          </div>
        </transition>
      </div>

      <!-- Role & Permissions Points Badge -->
      <div
        v-if="!SOLO_MODE"
        class="points-badge"
        :class="{ 'badge-admin': isSuperAdmin, 'badge-cm': isCommunityManager, 'badge-media-buyer': !isSuperAdmin && !isCommunityManager }"
        :title="isSuperAdmin ? 'Permission : Niveau 50 (Admin - Saisie & Gestion totale)' : isCommunityManager ? 'Permission : Niveau 20 (Gestionnaire de Communauté - Commission 20% sur la marge)' : 'Permission : Niveau 10 (Vendeur / Affilié)'"
      >
        <ShieldCheck v-if="isSuperAdmin" :size="15" class="points-icon" />
        <Award v-else :size="15" class="points-icon" />
        <span class="points-count">{{ user?.role?.point || 0 }} pts</span>
        <span class="points-label">{{ isSuperAdmin ? 'Admin' : isCommunityManager ? 'Gestionnaire de Communauté' : (user?.role?.label || 'Vendeur') }}</span>
      </div>

      <!-- Quick Action: New Sale (Reserved for Admin) -->
      <router-link v-if="isSuperAdmin && route.name !== 'ventes'" to="/ventes?action=nouvelle" class="btn btn-primary btn-sm">
        <Plus :size="15" />
        <span>Nouvelle Vente</span>
      </router-link>
      <div v-else-if="!isSuperAdmin && !SOLO_MODE" class="sales-restricted-badge" title="Seul l'administrateur peut enregistrer de nouvelles ventes">
        <Lock :size="13" class="text-primary" />
        <span>Saisie ventes réservée à l'Admin</span>
      </div>
    </div>
  </header>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Plus, Award, ShieldCheck, Lock, RefreshCw, Moon, Sun, Monitor, HardDriveDownload, Loader2 } from '@lucide/vue'
import { useAuth } from '../composables/useAuth'
import { useTheme } from '../composables/useTheme'
import { useToast } from '../composables/useToast'
import { SOLO_MODE } from '../config'
import apiClient from '../api/client'

const route = useRoute()
const { user, isAuthenticated, isSuperAdmin, isCommunityManager } = useAuth()
const { themeMode, cycleTheme } = useTheme()
const toast = useToast()

// Local SQLite backup state
const isBackingUp = ref(false)

const formatBackupSize = (bytes) => {
  const num = Number(bytes)
  if (!Number.isFinite(num) || num < 0) return ''
  if (num >= 1024 * 1024) {
    return `${(num / (1024 * 1024)).toFixed(2).replace('.', ',')} Mo`
  }
  return `${(num / 1024).toFixed(1).replace('.', ',')} Ko`
}

const triggerBackup = async () => {
  if (isBackingUp.value) return
  isBackingUp.value = true
  try {
    const res = await apiClient.post('/backup-db/')
    const filename = res.data?.filename || 'sauvegarde.sqlite3'
    const sizeLabel = formatBackupSize(res.data?.size_bytes)
    const msg = sizeLabel
      ? `Sauvegarde créée : ${filename} (${sizeLabel})`
      : `Sauvegarde créée : ${filename}`
    toast.success(msg)
    window.dispatchEvent(new CustomEvent('database-backed-up', { detail: res.data }))
  } catch (err) {
    const msg = err.response?.data?.error || err.response?.data?.message || 'Échec de la sauvegarde locale SQLite.'
    toast.error(msg)
  } finally {
    isBackingUp.value = false
  }
}

const themeTitle = computed(() => {
  if (themeMode.value === 'dark') return 'Thème : Sombre (cliquer pour passer en Clair)'
  if (themeMode.value === 'light') return 'Thème : Clair (cliquer pour passer en Système)'
  return 'Thème : Système (cliquer pour passer en Sombre)'
})

// Sync state
const isSyncing = ref(false)
const syncStatus = ref(null) // 'success' | 'error' | null
const cloudConnected = ref(true)
const remoteConfigured = ref(false)
const toastMessage = ref('')
const toastType = ref('success')
let toastTimeout = null

const syncTitle = computed(() => {
  if (isSyncing.value) return 'Synchronisation en cours...'
  return 'Synchroniser la base locale avec le cloud Neon (bidirectionnel)'
})

const syncDotClass = computed(() => {
  if (isSyncing.value) return 'dot-syncing'
  if (syncStatus.value === 'success') return 'dot-success'
  if (syncStatus.value === 'error') return 'dot-error'
  return cloudConnected.value ? 'dot-idle' : 'dot-offline'
})

const showToast = (message, type = 'success', duration = 4000) => {
  toastMessage.value = message
  toastType.value = type
  if (toastTimeout) clearTimeout(toastTimeout)
  toastTimeout = setTimeout(() => {
    toastMessage.value = ''
  }, duration)
}

const checkRemoteStatus = async () => {
  try {
    const res = await apiClient.get('/sync/')
    remoteConfigured.value = !!res.data?.configured
    cloudConnected.value = !!res.data?.connected
  } catch {
    remoteConfigured.value = false
    cloudConnected.value = false
  }
}

const triggerSync = async () => {
  if (isSyncing.value) return
  isSyncing.value = true
  syncStatus.value = null

  try {
    const res = await apiClient.post('/sync/', { direction: 'both' })
    syncStatus.value = 'success'
    cloudConnected.value = true
    showToast(res.data?.message || 'Synchronisation réussie avec succès !', 'success')
    window.dispatchEvent(new CustomEvent('database-synced'))
  } catch (err) {
    syncStatus.value = 'error'
    const msg = err.response?.data?.message || err.response?.data?.error || 'Erreur lors de la synchronisation avec le cloud.'
    showToast(msg, 'error', 6000)
  } finally {
    isSyncing.value = false
    setTimeout(() => {
      if (syncStatus.value === 'success') {
        syncStatus.value = null
      }
    }, 5000)
  }
}

onMounted(() => {
  if (isAuthenticated.value) {
    checkRemoteStatus()
  }
})

const PAGE_TITLES = {
  dashboard: 'Tableau de bord',
  ventes: 'Ventes',
  produits: 'Produits & Licences',
  clients: 'Clients',
  provenances: 'Canaux de provenance',
  fournisseurs: 'Fournisseurs',
  paiements: 'Modes de règlement',
  utilisateurs: 'Équipe & Utilisateurs',
  profil: 'Mon Profil',
}

const pageTitle = computed(() => PAGE_TITLES[route.name] || 'Licence Pro')
</script>

<style scoped>
.top-navbar {
  height: var(--navbar-height);
  background: var(--bg-navbar);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 1.75rem;
  position: sticky;
  top: 0;
  z-index: 30;
}

.top-navbar::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: var(--brand-accent-bar);
  pointer-events: none;
}

.page-title {
  font-size: 1.05rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-main);
}

.navbar-right {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.btn-theme-toggle,
.btn-backup {
  width: 32px;
  height: 32px;
  border-radius: var(--radius-sm);
  background: var(--bg-surface-1);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
}

.btn-theme-toggle:hover:not(:disabled),
.btn-backup:hover:not(:disabled) {
  background: var(--bg-surface-2);
  border-color: var(--border-strong);
  color: var(--text-main);
}

.points-badge {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.3rem 0.75rem;
  border-radius: var(--radius-full);
  font-size: 0.78rem;
  font-weight: 600;
}

.badge-admin {
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
}

.badge-media-buyer {
  background: var(--emerald-soft);
  border: 1px solid var(--emerald-border);
  color: var(--emerald-text);
}

.badge-cm {
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  color: var(--amber-text);
}

.points-label {
  font-size: 0.7rem;
  opacity: 0.85;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding-left: 0.35rem;
  border-left: 1px solid currentColor;
}

.sales-restricted-badge {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.35rem 0.75rem;
  border-radius: var(--radius-sm);
  background: var(--bg-surface-1);
  border: 1px dashed var(--border-default);
  font-size: 0.76rem;
  color: var(--text-muted);
}

/* Synchronization Button & Status */
.sync-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.btn-sync {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  height: 32px;
  padding: 0 0.75rem;
  border-radius: var(--radius-sm);
  background: var(--bg-surface-1);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast);
}

.btn-sync:hover:not(:disabled) {
  background: var(--bg-surface-2);
  border-color: var(--border-strong);
  color: var(--text-main);
}

.btn-sync:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.btn-sync .spin-icon {
  color: var(--primary-hover);
}

.sync-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  display: inline-block;
}

.dot-idle {
  background: var(--emerald);
}

.dot-syncing {
  background: var(--primary);
}

.dot-success {
  background: var(--emerald);
}

.dot-error {
  background: var(--rose);
}

.dot-offline {
  background: var(--text-muted);
}

.sync-toast {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  min-width: 240px;
  max-width: 360px;
  padding: 0.6rem 0.9rem;
  border-radius: var(--radius-sm);
  font-size: 0.78rem;
  font-weight: 500;
  line-height: 1.4;
  z-index: 100;
  box-shadow: var(--shadow-popover);
}

.sync-toast.success {
  background: var(--bg-surface-1);
  border: 1px solid var(--emerald-border);
  color: var(--emerald-text);
}

.sync-toast.error {
  background: var(--bg-surface-1);
  border: 1px solid var(--rose-border);
  color: var(--rose-text);
}

.toast-fade-enter-active,
.toast-fade-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.toast-fade-enter-from,
.toast-fade-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
