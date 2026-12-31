<template>
  <header class="top-navbar">
    <div class="navbar-left">
      <h2 class="page-title">{{ pageTitle }}</h2>
    </div>

    <div class="navbar-right">
      <!-- Cloud Synchronization Button -->
      <div class="sync-wrapper">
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
          <RefreshCw :size="15" :class="{ 'spin-icon': isSyncing }" />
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
        class="points-badge"
        :class="{ 'badge-admin': isSuperAdmin, 'badge-cm': isCommunityManager, 'badge-media-buyer': !isSuperAdmin && !isCommunityManager }"
        :title="isSuperAdmin ? 'Permission : Niveau 50 (Admin - Saisie & Gestion totale)' : isCommunityManager ? 'Permission : Niveau 20 (Gestionnaire de Communauté - Commission 20% sur la marge)' : 'Permission : Niveau 10 (Vendeur / Affilié)'"
      >
        <ShieldCheck v-if="isSuperAdmin" :size="16" class="points-icon" />
        <Award v-else :size="16" class="points-icon" />
        <span class="points-count">{{ user?.role?.point || 0 }} pts</span>
        <span class="points-label">{{ isSuperAdmin ? 'Admin' : isCommunityManager ? 'Gestionnaire de Communauté' : (user?.role?.label || 'Vendeur') }}</span>
      </div>

      <!-- Quick Action: New Sale (Reserved for Admin) -->
      <router-link v-if="isSuperAdmin" to="/ventes?action=nouvelle" class="btn btn-primary btn-sm">
        <Plus :size="16" />
        <span>Nouvelle Vente</span>
      </router-link>
      <div v-else class="sales-restricted-badge" title="Seul l'administrateur peut enregistrer de nouvelles ventes">
        <Lock :size="13" class="text-primary" />
        <span>Saisie ventes réservée à l'Admin</span>
      </div>
    </div>
  </header>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { Plus, Award, ShieldCheck, Lock, RefreshCw } from '@lucide/vue'
import { useAuth } from '../composables/useAuth'
import apiClient from '../api/client'

const route = useRoute()
const { user, isSuperAdmin, isCommunityManager } = useAuth()

// Sync state
const isSyncing = ref(false)
const syncStatus = ref(null) // 'success' | 'error' | null
const cloudConnected = ref(true)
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
    cloudConnected.value = !!res.data?.connected
  } catch {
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
  checkRemoteStatus()
})

const pageTitle = computed(() => {
  switch (route.name) {
    case 'dashboard': return 'Tableau de bord'
    case 'ventes': return 'Gestion des Ventes'
    case 'produits': return 'Catalogue des Produits'
    case 'clients': return 'Gestion des Clients'
    case 'profil': return 'Mon Profil'
    default: return 'Licence Pro'
  }
})
</script>

<style scoped>
.top-navbar {
  height: 70px;
  background: rgba(13, 19, 31, 0.6);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 2rem;
  position: sticky;
  top: 0;
  z-index: 30;
}

.page-title {
  font-size: 1.25rem;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.navbar-right {
  display: flex;
  align-items: center;
  gap: 1.25rem;
}

.points-badge {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.35rem 0.85rem;
  border-radius: 9999px;
  font-size: 0.825rem;
  font-weight: 700;
  transition: all 0.2s ease;
}

.badge-admin {
  background: rgba(0, 210, 255, 0.12);
  border: 1px solid rgba(0, 210, 255, 0.4);
  color: #00d2ff;
  box-shadow: 0 0 15px rgba(0, 210, 255, 0.18);
}

.badge-admin .points-icon {
  color: #00d2ff;
}

.badge-media-buyer {
  background: rgba(16, 185, 129, 0.12);
  border: 1px solid rgba(16, 185, 129, 0.35);
  color: #10b981;
  box-shadow: 0 0 15px rgba(16, 185, 129, 0.15);
}

.badge-media-buyer .points-icon {
  color: #10b981;
}

.badge-cm {
  background: rgba(99, 102, 241, 0.15);
  border: 1px solid rgba(99, 102, 241, 0.4);
  color: #818cf8;
  box-shadow: 0 0 15px rgba(99, 102, 241, 0.2);
}

.badge-cm .points-icon {
  color: #818cf8;
}

.points-label {
  font-size: 0.725rem;
  opacity: 0.85;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  padding-left: 0.25rem;
  border-left: 1px solid currentColor;
}

.sales-restricted-badge {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.4rem 0.85rem;
  border-radius: var(--radius-md);
  background: rgba(13, 22, 41, 0.6);
  border: 1px dashed rgba(255, 255, 255, 0.15);
  font-size: 0.775rem;
  color: var(--text-muted);
}

.btn-sm {
  padding: 0.5rem 1rem;
  font-size: 0.825rem;
}

/* Synchronization Button & Status */
.sync-wrapper {
  position: relative;
  display: flex;
  align-items: center;
}

.btn-sync {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.42rem 0.85rem;
  border-radius: var(--radius-md, 8px);
  background: rgba(30, 41, 59, 0.7);
  border: 1px solid rgba(255, 255, 255, 0.12);
  color: #e2e8f0;
  font-size: 0.825rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.btn-sync:hover:not(:disabled) {
  background: rgba(51, 65, 85, 0.85);
  border-color: rgba(0, 210, 255, 0.4);
  color: #ffffff;
  box-shadow: 0 0 12px rgba(0, 210, 255, 0.2);
}

.btn-sync:disabled {
  opacity: 0.75;
  cursor: not-allowed;
}

.spin-icon {
  animation: spin 1s linear infinite;
  color: #00d2ff;
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.sync-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  display: inline-block;
  transition: all 0.25s ease;
}

.dot-idle {
  background: #10b981;
  box-shadow: 0 0 6px #10b981;
}

.dot-syncing {
  background: #00d2ff;
  box-shadow: 0 0 8px #00d2ff;
}

.dot-success {
  background: #10b981;
  box-shadow: 0 0 8px #10b981;
}

.dot-error {
  background: #ef4444;
  box-shadow: 0 0 8px #ef4444;
}

.dot-offline {
  background: #64748b;
}

.sync-toast {
  position: absolute;
  top: calc(100% + 10px);
  right: 0;
  min-width: 260px;
  max-width: 380px;
  padding: 0.65rem 1rem;
  border-radius: 8px;
  font-size: 0.8rem;
  font-weight: 500;
  line-height: 1.4;
  z-index: 100;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(10px);
}

.sync-toast.success {
  background: rgba(16, 185, 129, 0.15);
  border: 1px solid rgba(16, 185, 129, 0.4);
  color: #34d399;
}

.sync-toast.error {
  background: rgba(239, 68, 68, 0.15);
  border: 1px solid rgba(239, 68, 68, 0.4);
  color: #f87171;
}

.toast-fade-enter-active,
.toast-fade-leave-active {
  transition: all 0.25s ease;
}

.toast-fade-enter-from,
.toast-fade-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
