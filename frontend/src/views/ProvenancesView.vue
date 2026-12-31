<template>
  <div class="provenances-view">
    <!-- KPI Summary Strip -->
    <div class="kpi-grid">
      <div class="card kpi-card">
        <div class="kpi-icon-box cyan">
          <Share2 :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Total canaux</span>
          <span class="kpi-value tabular-nums">{{ formatNumber(provenances.length) }}</span>
        </div>
      </div>

      <div class="card kpi-card">
        <div class="kpi-icon-box emerald">
          <Users :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Clients attribués</span>
          <span class="kpi-value text-emerald tabular-nums">{{ formatNumber(totalClientsAssigned) }}</span>
        </div>
      </div>

      <div class="card kpi-card">
        <div class="kpi-icon-box amber">
          <Award :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Meilleur canal</span>
          <span class="kpi-value text-amber kpi-truncate" :title="topChannelName">
            {{ topChannelName }}
          </span>
        </div>
      </div>
    </div>

    <!-- Single-Row Toolbar + Quick Suggestions -->
    <div class="card toolbar">
      <div class="toolbar-row">
        <div class="search-box">
          <Search :size="16" class="search-icon" />
          <input
            id="prov-search"
            v-model="searchQuery"
            name="prov-search"
            type="text"
            class="form-input search-input"
            placeholder="Rechercher un canal (Facebook, WhatsApp, TikTok)..."
            aria-label="Rechercher un canal de provenance"
          />
          <button
            v-if="searchQuery"
            type="button"
            class="btn-clear-search"
            aria-label="Effacer la recherche"
            @click="searchQuery = ''"
          >
            <X :size="14" />
          </button>
        </div>

        <button type="button" class="btn btn-primary" @click="openCreateModal">
          <Plus :size="16" />
          <span>Nouveau Canal</span>
        </button>
      </div>

      <div class="quick-tags">
        <span class="quick-tags-label">Suggestions rapides :</span>
        <div class="tag-chips">
          <button
            v-for="sugg in quickSuggestions"
            :key="sugg"
            type="button"
            class="chip-btn"
            :disabled="isChannelExisting(sugg) || quickAddingLabel === sugg"
            :title="isChannelExisting(sugg) ? 'Déjà ajouté' : 'Ajouter ' + sugg"
            @click="quickAddSuggestion(sugg)"
          >
            <Plus :size="11" />
            <span>{{ sugg }}</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Skeleton Loading State -->
    <div v-if="loading" class="cards-grid" aria-busy="true" aria-label="Chargement des canaux">
      <div v-for="n in 6" :key="n" class="card prov-card">
        <div class="prov-card-header">
          <span class="skeleton-bar" style="width: 40px; height: 40px; border-radius: 10px; flex-shrink: 0;"></span>
          <div style="flex: 1; display: flex; flex-direction: column; gap: 0.45rem;">
            <span class="skeleton-bar" style="width: 60%; height: 14px;"></span>
            <span class="skeleton-bar" style="width: 35%; height: 11px;"></span>
          </div>
        </div>
        <div class="prov-stats">
          <span class="skeleton-bar" style="width: 100%; height: 12px;"></span>
          <span class="skeleton-bar" style="width: 100%; height: 4px; border-radius: 9999px;"></span>
          <span class="skeleton-bar" style="width: 48%; height: 10px;"></span>
        </div>
        <div class="prov-card-actions">
          <span class="skeleton-bar" style="width: 88px; height: 28px; border-radius: 8px;"></span>
          <span class="skeleton-bar" style="width: 30px; height: 30px; border-radius: 6px;"></span>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else-if="filteredProvenances.length === 0" class="card empty-state">
      <div class="empty-icon-wrap">
        <Compass :size="28" class="text-muted" />
      </div>
      <h3>Aucun canal de provenance trouvé</h3>
      <p class="text-secondary text-sm">
        {{
          searchQuery
            ? 'Aucun canal ne correspond à votre recherche.'
            : "Commencez par ajouter votre premier canal d'acquisition client."
        }}
      </p>
      <div class="empty-actions">
        <button
          v-if="searchQuery"
          type="button"
          class="btn btn-secondary btn-sm"
          @click="searchQuery = ''"
        >
          Réinitialiser la recherche
        </button>
        <button type="button" class="btn btn-primary btn-sm" @click="openCreateModal">
          <Plus :size="15" />
          <span>Créer un canal</span>
        </button>
      </div>
    </div>

    <!-- Provenance Cards Grid -->
    <div v-else class="cards-grid">
      <div
        v-for="prov in filteredProvenances"
        :key="prov.id"
        class="card prov-card animate-fade"
      >
        <div class="prov-card-header">
          <div
            class="prov-badge-icon"
            :style="{
              background: getChannelColor(prov.label).bg,
              color: getChannelColor(prov.label).text,
              borderColor: getChannelColor(prov.label).border
            }"
          >
            <component :is="getChannelIcon(prov.label)" :size="18" />
          </div>
          <div class="prov-meta">
            <h3 class="prov-title" :title="prov.label">{{ prov.label }}</h3>
            <span class="prov-id tabular-nums">ID #{{ prov.id }}</span>
          </div>
        </div>

        <div class="prov-stats">
          <div class="stat-row">
            <span class="stat-title">Clients rattachés</span>
            <span class="stat-num tabular-nums">{{ formatNumber(prov.clients_count || 0) }}</span>
          </div>
          <div class="progress-track">
            <div
              class="progress-fill"
              :style="{
                width: `${getPercentage(prov.clients_count)}%`,
                backgroundColor: getChannelColor(prov.label).text
              }"
            ></div>
          </div>
          <div class="stat-footer-text tabular-nums">
            {{ getPercentage(prov.clients_count) }}% du portefeuille client
          </div>
        </div>

        <div class="prov-card-actions">
          <button
            type="button"
            class="btn btn-secondary btn-sm"
            title="Modifier le libellé"
            @click="openEditModal(prov)"
          >
            <Edit2 :size="13" />
            <span>Modifier</span>
          </button>
          <button
            type="button"
            class="btn-icon btn-danger-icon"
            title="Supprimer ce canal"
            :aria-label="`Supprimer ${prov.label}`"
            @click="openDeleteModal(prov)"
          >
            <Trash2 :size="14" />
          </button>
        </div>
      </div>
    </div>

    <!-- Modal: Create / Edit Provenance -->
    <BaseModal
      v-model="showModal"
      :title="isEditing ? 'Modifier le canal' : 'Nouveau canal de provenance'"
      :subtitle="
        isEditing
          ? 'Mettez à jour le libellé de ce canal d\'acquisition.'
          : 'Ajoutez une source d\'acquisition pour suivre vos clients.'
      "
      size="sm"
      :persistent="submitting"
      @close="resetFormError"
    >
      <form id="prov-form" class="modal-form" @submit.prevent="saveProvenance">
        <div v-if="formError" class="error-banner" role="alert">
          <AlertCircle :size="15" class="flex-shrink-0" />
          <span>{{ formError }}</span>
        </div>

        <div class="form-group mb-0">
          <label for="prov-label" class="form-label">Nom du canal d'acquisition *</label>
          <input
            id="prov-label"
            v-model="form.label"
            name="label"
            type="text"
            class="form-input"
            placeholder="Ex: Facebook, WhatsApp, TikTok, Site Web..."
            required
            :disabled="submitting"
          />
          <span class="form-hint">Ce nom apparaîtra dans les fiches clients et les rapports de ventes.</span>
        </div>

        <div class="form-group mb-0">
          <span class="form-label-subtle">Modèles courants</span>
          <div class="chip-container">
            <button
              v-for="sugg in quickSuggestions"
              :key="sugg"
              type="button"
              class="chip-select"
              :class="{ active: form.label === sugg }"
              :disabled="submitting"
              @click="form.label = sugg"
            >
              {{ sugg }}
            </button>
          </div>
        </div>
      </form>

      <template #footer>
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="submitting"
          @click="closeModal"
        >
          Annuler
        </button>
        <button
          type="submit"
          form="prov-form"
          class="btn btn-primary"
          :disabled="submitting || !form.label.trim()"
        >
          <RefreshCw v-if="submitting" :size="14" class="spin-icon" />
          <span>{{ isEditing ? 'Enregistrer' : 'Créer le canal' }}</span>
        </button>
      </template>
    </BaseModal>

    <!-- ConfirmDialog: Delete Provenance -->
    <ConfirmDialog
      v-model="showDeleteConfirm"
      title="Supprimer le canal ?"
      :message="deleteMessage"
      confirm-text="Confirmer la suppression"
      cancel-text="Annuler"
      variant="danger"
      :loading="deleting"
      @confirm="confirmDelete(true)"
      @cancel="itemToDelete = null"
    >
      <div v-if="itemToDelete?.clients_count > 0" class="warning-box">
        <AlertCircle :size="16" class="text-amber flex-shrink-0" />
        <span>
          <strong>{{ formatNumber(itemToDelete.clients_count) }} client(s)</strong> utilisent actuellement ce canal.
          Leur provenance sera réinitialisée à <em>Non renseignée</em>.
        </span>
      </div>
    </ConfirmDialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  Share2,
  Users,
  Award,
  Search,
  Plus,
  Edit2,
  Trash2,
  X,
  RefreshCw,
  AlertCircle,
  Compass,
  Globe,
  MessageCircle,
  PhoneCall,
  UserCheck,
} from '@lucide/vue'
import apiClient from '../api/client'
import BaseModal from '../components/BaseModal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import { useToast } from '../composables/useToast'
import { formatNumber } from '../utils/formatters'

const toast = useToast()

const provenances = ref([])
const loading = ref(true)
const submitting = ref(false)
const deleting = ref(false)
const quickAddingLabel = ref('')
const searchQuery = ref('')

const showModal = ref(false)
const isEditing = ref(false)
const form = ref({ id: null, label: '' })
const formError = ref('')

const showDeleteConfirm = ref(false)
const itemToDelete = ref(null)

const quickSuggestions = [
  'Facebook',
  'WhatsApp',
  'TikTok',
  'Bouche à oreille',
  'Site Web',
  'Instagram',
  'LinkedIn',
  'Prospection directe',
  'Foire / Salon',
  'Recommandation client',
]

const totalClientsAssigned = computed(() =>
  provenances.value.reduce((acc, p) => acc + (p.clients_count || 0), 0)
)

const topChannelName = computed(() => {
  if (!provenances.value.length) return 'Aucun'
  const sorted = [...provenances.value].sort((a, b) => (b.clients_count || 0) - (a.clients_count || 0))
  if (!sorted[0].clients_count) return sorted[0].label
  return `${sorted[0].label} (${formatNumber(sorted[0].clients_count)})`
})

const filteredProvenances = computed(() => {
  const q = searchQuery.value.toLowerCase().trim()
  if (!q) return provenances.value
  return provenances.value.filter((p) => (p.label || '').toLowerCase().includes(q))
})

const deleteMessage = computed(() => {
  if (!itemToDelete.value) return ''
  return `Êtes-vous sûr de vouloir supprimer définitivement le canal « ${itemToDelete.value.label} » ?`
})

function isChannelExisting(label) {
  return provenances.value.some((p) => (p.label || '').toLowerCase() === label.toLowerCase())
}

function getPercentage(count) {
  if (!totalClientsAssigned.value || !count) return 0
  return Math.round((count / totalClientsAssigned.value) * 100)
}

function getChannelColor(label) {
  const l = (label || '').toLowerCase()
  if (l.includes('facebook')) return { bg: 'rgba(59, 130, 246, 0.14)', text: '#60a5fa', border: 'rgba(59, 130, 246, 0.28)' }
  if (l.includes('whatsapp')) return { bg: 'rgba(16, 185, 129, 0.14)', text: '#34d399', border: 'rgba(16, 185, 129, 0.28)' }
  if (l.includes('tiktok')) return { bg: 'rgba(244, 63, 94, 0.14)', text: '#fb7185', border: 'rgba(244, 63, 94, 0.28)' }
  if (l.includes('insta')) return { bg: 'rgba(236, 72, 153, 0.14)', text: '#f472b6', border: 'rgba(236, 72, 153, 0.28)' }
  if (l.includes('linkedin')) return { bg: 'rgba(14, 165, 233, 0.14)', text: '#38bdf8', border: 'rgba(14, 165, 233, 0.28)' }
  if (l.includes('site') || l.includes('web')) return { bg: 'rgba(14, 165, 233, 0.14)', text: '#38bdf8', border: 'rgba(14, 165, 233, 0.28)' }
  if (l.includes('bouche') || l.includes('recommandation')) return { bg: 'rgba(245, 158, 11, 0.14)', text: '#fbbf24', border: 'rgba(245, 158, 11, 0.28)' }
  return { bg: 'rgba(139, 92, 246, 0.14)', text: '#a78bfa', border: 'rgba(139, 92, 246, 0.28)' }
}

function getChannelIcon(label) {
  const l = (label || '').toLowerCase()
  if (l.includes('whatsapp') || l.includes('message')) return MessageCircle
  if (l.includes('site') || l.includes('web')) return Globe
  if (l.includes('phone') || l.includes('appel')) return PhoneCall
  if (l.includes('bouche') || l.includes('recommandation')) return UserCheck
  return Share2
}

async function fetchProvenances() {
  loading.value = true
  try {
    const res = await apiClient.get('/clients/provenances/')
    provenances.value = res.data?.results ?? res.data ?? []
  } catch (err) {
    toast.error(err.response?.data?.error || 'Impossible de charger les canaux de provenance.')
  } finally {
    loading.value = false
  }
}

function openCreateModal() {
  isEditing.value = false
  form.value = { id: null, label: '' }
  formError.value = ''
  showModal.value = true
}

function openEditModal(prov) {
  isEditing.value = true
  form.value = { id: prov.id, label: prov.label }
  formError.value = ''
  showModal.value = true
}

function resetFormError() {
  formError.value = ''
}

function closeModal() {
  showModal.value = false
  formError.value = ''
}

async function saveProvenance() {
  const label = form.value.label.trim()
  if (!label) return

  submitting.value = true
  formError.value = ''

  try {
    if (isEditing.value) {
      await apiClient.put(`/clients/provenances/${form.value.id}/`, { label })
      toast.success(`Canal « ${label} » mis à jour.`)
    } else {
      await apiClient.post('/clients/provenances/', { label })
      toast.success(`Canal « ${label} » ajouté.`)
    }
    closeModal()
    await fetchProvenances()
  } catch (err) {
    const msg =
      err.response?.data?.label?.[0] ||
      err.response?.data?.error ||
      "Erreur lors de l'enregistrement."
    formError.value = msg
  } finally {
    submitting.value = false
  }
}

async function quickAddSuggestion(sugg) {
  if (isChannelExisting(sugg) || quickAddingLabel.value) return
  quickAddingLabel.value = sugg
  try {
    await apiClient.post('/clients/provenances/', { label: sugg })
    toast.success(`Canal « ${sugg} » ajouté.`)
    await fetchProvenances()
  } catch (err) {
    toast.error(err.response?.data?.label?.[0] || err.response?.data?.error || `Impossible d'ajouter « ${sugg} ».`)
  } finally {
    quickAddingLabel.value = ''
  }
}

function openDeleteModal(prov) {
  itemToDelete.value = prov
  showDeleteConfirm.value = true
}

async function confirmDelete(force = false) {
  if (!itemToDelete.value) return
  const target = itemToDelete.value
  deleting.value = true

  try {
    const url = `/clients/provenances/${target.id}/${force ? '?force=true' : ''}`
    await apiClient.delete(url)
    toast.success(`Canal « ${target.label} » supprimé.`)
    showDeleteConfirm.value = false
    itemToDelete.value = null
    await fetchProvenances()
  } catch (err) {
    toast.error(err.response?.data?.error || 'Erreur lors de la suppression du canal.')
  } finally {
    deleting.value = false
  }
}

onMounted(() => {
  fetchProvenances()
})
</script>

<style scoped>
.provenances-view {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

/* KPI Strip */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1rem;
}

@media (max-width: 760px) {
  .kpi-grid {
    grid-template-columns: 1fr;
  }
}

.kpi-card {
  display: flex;
  align-items: center;
  gap: 0.9rem;
  padding: 0.95rem 1.15rem;
}

.kpi-icon-box {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 1px solid transparent;
}

.kpi-icon-box.cyan {
  background: var(--primary-soft);
  color: var(--primary-hover);
  border-color: var(--primary-border);
}

.kpi-icon-box.emerald {
  background: var(--emerald-soft);
  color: var(--emerald-text);
  border-color: var(--emerald-border);
}

.kpi-icon-box.amber {
  background: var(--amber-soft);
  color: var(--amber-text);
  border-color: var(--amber-border);
}

.kpi-body {
  display: flex;
  flex-direction: column;
  min-width: 0;
  gap: 0.1rem;
}

.kpi-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.kpi-value {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.25;
}

.kpi-truncate {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Toolbar */
.toolbar {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  padding: 0.9rem 1.15rem;
}

.toolbar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
}

@media (max-width: 640px) {
  .toolbar-row {
    flex-direction: column;
    align-items: stretch;
  }
}

.search-box {
  position: relative;
  flex: 1;
  min-width: 0;
  max-width: 460px;
}

@media (max-width: 640px) {
  .search-box {
    max-width: none;
  }
}

.search-icon {
  position: absolute;
  left: 0.85rem;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-muted);
  pointer-events: none;
}

.form-input.search-input {
  width: 100%;
  padding-left: 2.4rem;
  padding-right: 2.2rem;
}

.btn-clear-search {
  position: absolute;
  right: 0.65rem;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--radius-xs);
  color: var(--text-muted);
  cursor: pointer;
  transition: color var(--transition-fast), background-color var(--transition-fast);
}

.btn-clear-search:hover {
  color: var(--text-main);
  background: var(--bg-surface-2);
}

.quick-tags {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding-top: 0.7rem;
  border-top: 1px solid var(--border-subtle);
}

.quick-tags-label {
  font-size: 0.75rem;
  font-weight: 500;
  color: var(--text-secondary);
  white-space: nowrap;
}

.tag-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
}

.chip-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  border-radius: var(--radius-full);
  padding: 0.22rem 0.6rem;
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 500;
  cursor: pointer;
  transition: background-color var(--transition-fast), color var(--transition-fast), border-color var(--transition-fast);
}

.chip-btn:hover:not(:disabled) {
  background: var(--primary-soft);
  color: var(--primary-hover);
  border-color: var(--primary-border);
}

.chip-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* Cards Grid */
.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(265px, 1fr));
  gap: 1rem;
}

@media (min-width: 1024px) {
  .cards-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

.prov-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 0.95rem;
  padding: 1.1rem 1.15rem;
}

.prov-card:hover {
  border-color: var(--border-default);
}

.prov-card-header {
  display: flex;
  align-items: center;
  gap: 0.8rem;
}

.prov-badge-icon {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-md);
  border: 1px solid transparent;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.prov-meta {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.prov-title {
  font-size: 0.98rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.prov-id {
  font-size: 0.72rem;
  font-family: var(--font-mono);
  color: var(--text-muted);
}

.prov-stats {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  background: var(--bg-inset);
  padding: 0.75rem 0.85rem;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
}

.stat-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.stat-title {
  font-size: 0.78rem;
  color: var(--text-secondary);
}

.stat-num {
  font-family: var(--font-mono);
  font-weight: 700;
  font-size: 0.95rem;
  color: var(--text-main);
}

.progress-track {
  width: 100%;
  height: 4px;
  background: var(--bg-surface-3);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  border-radius: var(--radius-full);
  transition: width 0.35s ease;
}

.stat-footer-text {
  font-size: 0.74rem;
  color: var(--text-secondary);
}

.prov-card-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-top: 1px solid var(--border-subtle);
  padding-top: 0.75rem;
}

.btn-danger-icon:hover:not(:disabled) {
  background: var(--rose-soft);
  border-color: var(--rose-border);
  color: var(--rose-text);
}

/* Modal Form */
.modal-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.mb-0 {
  margin-bottom: 0;
}

.form-label-subtle {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.chip-container {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
}

.chip-select {
  background: var(--bg-surface-1);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  border-radius: var(--radius-full);
  padding: 0.25rem 0.65rem;
  font-family: var(--font-sans);
  font-size: 0.74rem;
  font-weight: 500;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.chip-select:hover:not(:disabled) {
  border-color: var(--primary-border);
  color: var(--primary-hover);
  background: var(--primary-soft);
}

.chip-select.active {
  background: var(--primary-soft);
  border-color: var(--primary);
  color: var(--primary-hover);
  font-weight: 600;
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

.warning-box {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  color: var(--amber-text);
  padding: 0.7rem 0.85rem;
  border-radius: var(--radius-sm);
  font-size: 0.8rem;
  line-height: 1.45;
}

/* Empty State */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 3rem 1.5rem;
  gap: 0.5rem;
}

.empty-icon-wrap {
  width: 56px;
  height: 56px;
  border-radius: var(--radius-full);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 0.35rem;
}

.empty-state h3 {
  font-size: 1rem;
  margin: 0;
}

.empty-actions {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin-top: 0.75rem;
}
</style>
