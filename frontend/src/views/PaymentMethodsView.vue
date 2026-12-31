<template>
  <div class="payments-view">
    <!-- KPI Summary Strip -->
    <div class="kpi-grid">
      <div class="card kpi-card">
        <div class="kpi-icon-box cyan">
          <CreditCard :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Total canaux</span>
          <span class="kpi-value tabular-nums">{{ formatNumber(methods.length) }}</span>
        </div>
      </div>

      <div class="card kpi-card">
        <div class="kpi-icon-box emerald">
          <CheckCircle2 :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Canaux actifs</span>
          <span class="kpi-value text-emerald tabular-nums">{{ formatNumber(activeCount) }}</span>
        </div>
      </div>

      <div class="card kpi-card">
        <div class="kpi-icon-box amber">
          <Wallet :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Ventes associées</span>
          <span class="kpi-value text-amber tabular-nums">{{ formatNumber(totalSalesCount) }}</span>
        </div>
      </div>
    </div>

    <!-- Single-Row Toolbar -->
    <div class="card toolbar">
      <div class="search-box">
        <Search :size="16" class="search-icon" />
        <input
          id="pm-search"
          v-model="searchQuery"
          name="pm-search"
          type="text"
          class="form-input search-input"
          placeholder="Rechercher par nom (MVola, BNI) ou coordonnées..."
          aria-label="Rechercher un mode de règlement"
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

      <div class="segmented-tabs" role="tablist" aria-label="Filtrer par statut">
        <button
          type="button"
          role="tab"
          :aria-selected="statusFilter === 'all'"
          class="pill-btn"
          :class="{ active: statusFilter === 'all' }"
          @click="statusFilter = 'all'"
        >
          <span>Tous</span>
          <span class="pill-count tabular-nums">{{ methods.length }}</span>
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="statusFilter === 'active'"
          class="pill-btn"
          :class="{ active: statusFilter === 'active' }"
          @click="statusFilter = 'active'"
        >
          <span>Actifs</span>
          <span class="pill-count tabular-nums">{{ activeCount }}</span>
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="statusFilter === 'inactive'"
          class="pill-btn"
          :class="{ active: statusFilter === 'inactive' }"
          @click="statusFilter = 'inactive'"
        >
          <span>Inactifs</span>
          <span class="pill-count tabular-nums">{{ inactiveCount }}</span>
        </button>
      </div>

      <button type="button" class="btn btn-primary toolbar-cta" @click="openCreateModal">
        <Plus :size="16" />
        <span>Nouveau Mode</span>
      </button>
    </div>

    <!-- Skeleton Loading State -->
    <div v-if="loading" class="methods-grid" aria-busy="true" aria-label="Chargement des modes de règlement">
      <div v-for="n in 6" :key="n" class="card method-card">
        <div class="card-header-row">
          <div class="method-brand">
            <span class="skeleton-bar" style="width: 40px; height: 40px; border-radius: 10px; flex-shrink: 0;"></span>
            <div style="display: flex; flex-direction: column; gap: 0.4rem;">
              <span class="skeleton-bar" style="width: 130px; height: 14px;"></span>
              <span class="skeleton-bar" style="width: 82px; height: 10px;"></span>
            </div>
          </div>
          <span class="skeleton-bar" style="width: 62px; height: 24px; border-radius: 9999px;"></span>
        </div>
        <div class="method-details-box">
          <span class="skeleton-bar" style="width: 55%; height: 10px;"></span>
          <span class="skeleton-bar" style="width: 90%; height: 12px;"></span>
          <span class="skeleton-bar" style="width: 72%; height: 12px;"></span>
        </div>
        <div class="card-footer-row">
          <span class="skeleton-bar" style="width: 72px; height: 12px;"></span>
          <span class="skeleton-bar" style="width: 112px; height: 28px; border-radius: 8px;"></span>
        </div>
      </div>
    </div>

    <!-- Payment Methods Grid -->
    <div v-else-if="filteredMethods.length" class="methods-grid">
      <div
        v-for="item in filteredMethods"
        :key="item.id"
        class="card method-card animate-fade"
        :class="{ 'card-inactive': !item.is_active }"
      >
        <div class="card-header-row">
          <div class="method-brand">
            <div class="brand-avatar" :class="getMethodTheme(item.label)">
              <component :is="getMethodIcon(item.label)" :size="18" />
            </div>
            <div class="brand-text">
              <h3 class="method-label" :title="item.label">{{ item.label }}</h3>
              <span class="brand-type-badge">{{ getMethodTypeName(item.label) }}</span>
            </div>
          </div>

          <button
            type="button"
            class="status-toggle-btn"
            :class="item.is_active ? 'toggle-on' : 'toggle-off'"
            :title="item.is_active ? 'Cliquer pour désactiver' : 'Cliquer pour activer'"
            :disabled="togglingId === item.id"
            @click="toggleActive(item)"
          >
            <span class="toggle-indicator"></span>
            <span>{{ item.is_active ? 'Actif' : 'Désactivé' }}</span>
          </button>
        </div>

        <div class="method-details-box">
          <div class="details-header">
            <span class="details-label">Instructions client &amp; Coordonnées</span>
            <button
              v-if="item.details"
              type="button"
              class="btn-copy-sm"
              title="Copier les coordonnées pour le client"
              @click="copyDetails(item)"
            >
              <Check v-if="copiedId === item.id" :size="12" class="text-emerald" />
              <Copy v-else :size="12" />
              <span>{{ copiedId === item.id ? 'Copié' : 'Copier' }}</span>
            </button>
          </div>
          <p v-if="item.details" class="details-text">{{ item.details }}</p>
          <p v-else class="details-empty">Aucune consigne ou numéro renseigné.</p>
        </div>

        <div class="card-footer-row">
          <div class="sales-counter" :title="`${item.ventes_count || 0} vente(s) enregistrée(s) avec ce mode`">
            <ShoppingCart :size="13" class="text-muted" />
            <span class="text-xs text-secondary tabular-nums">
              <strong class="text-main">{{ formatNumber(item.ventes_count || 0) }}</strong>
              {{ item.ventes_count === 1 ? 'vente' : 'ventes' }}
            </span>
          </div>

          <div class="card-actions">
            <button
              type="button"
              class="btn btn-secondary btn-xs"
              title="Modifier ce mode"
              @click="openEditModal(item)"
            >
              <Edit3 :size="12" />
              <span>Modifier</span>
            </button>

            <button
              type="button"
              class="btn-icon btn-danger-icon"
              title="Supprimer ce mode"
              :aria-label="`Supprimer ${item.label}`"
              @click="requestDelete(item)"
            >
              <Trash2 :size="14" />
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else class="card empty-state">
      <div class="empty-icon-wrap">
        <CreditCard :size="28" class="text-muted" />
      </div>
      <h3>Aucun mode de règlement trouvé</h3>
      <p v-if="searchQuery || statusFilter !== 'all'" class="text-secondary text-sm">
        Aucun résultat pour ces critères. Essayez de réinitialiser vos filtres.
      </p>
      <p v-else class="text-secondary text-sm">
        Ajoutez votre premier compte de réception (MVola, Orange Money, Espèces...) pour enregistrer des ventes.
      </p>
      <div class="empty-actions">
        <button
          v-if="searchQuery || statusFilter !== 'all'"
          type="button"
          class="btn btn-secondary btn-sm"
          @click="resetFilters"
        >
          Réinitialiser
        </button>
        <button type="button" class="btn btn-primary btn-sm" @click="openCreateModal">
          <Plus :size="15" />
          <span>Créer un mode</span>
        </button>
      </div>
    </div>

    <!-- Modal: Create / Edit Payment Method -->
    <BaseModal
      v-model="showModal"
      :title="isEditing ? 'Modifier le mode de règlement' : 'Nouveau mode de règlement'"
      :subtitle="
        isEditing
          ? 'Mise à jour des coordonnées et du statut.'
          : 'Ajoutez un nouveau canal de réception des paiements.'
      "
      size="md"
      :persistent="submitting"
    >
      <form id="pm-form" class="modal-form" @submit.prevent="submitForm">
        <div v-if="!isEditing" class="presets-group">
          <span class="presets-label">Modèles rapides en 1 clic</span>
          <div class="presets-row">
            <button
              v-for="preset in presets"
              :key="preset.label"
              type="button"
              class="preset-chip"
              :class="preset.theme"
              @click="applyPreset(preset)"
            >
              <component :is="preset.icon" :size="12" />
              <span>{{ preset.shortName }}</span>
            </button>
          </div>
        </div>

        <div class="form-group mb-0">
          <label for="pm-label" class="form-label">Nom du mode de paiement *</label>
          <input
            id="pm-label"
            v-model="form.label"
            name="label"
            type="text"
            class="form-input"
            placeholder="Ex: MVola Telma, Orange Money, Espèces..."
            required
            :disabled="submitting"
          />
        </div>

        <div class="form-group mb-0">
          <label for="pm-details" class="form-label">Coordonnées &amp; instructions client</label>
          <textarea
            id="pm-details"
            v-model="form.details"
            name="details"
            rows="3"
            class="form-textarea font-mono text-sm"
            placeholder="Ex: Numéro : 034 XX XXX XX (Titulaire : NOM Prénom)&#10;Tapez #111# pour valider le transfert."
            :disabled="submitting"
          ></textarea>
          <span class="form-hint">
            Ces informations pourront être copiées en 1 clic pour les transmettre rapidement aux clients.
          </span>
        </div>

        <label for="pm-is-active" class="checkbox-card">
          <input
            id="pm-is-active"
            v-model="form.is_active"
            name="is_active"
            type="checkbox"
            class="checkbox-native"
            :disabled="submitting"
          />
          <span class="checkbox-text">
            <strong>Mode actif</strong>
            <span class="text-xs text-muted">Proposé automatiquement dans le menu déroulant des ventes.</span>
          </span>
        </label>
      </form>

      <template #footer>
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="submitting"
          @click="showModal = false"
        >
          Annuler
        </button>
        <button
          type="submit"
          form="pm-form"
          class="btn btn-primary"
          :disabled="submitting || !form.label.trim()"
        >
          <RefreshCw v-if="submitting" :size="14" class="spin-icon" />
          <span>{{ isEditing ? 'Sauvegarder' : 'Créer le mode' }}</span>
        </button>
      </template>
    </BaseModal>

    <!-- ConfirmDialog: Delete or Deactivate Payment Method -->
    <ConfirmDialog
      v-model="showConfirmDialog"
      :title="confirmDialogTitle"
      :message="confirmDialogMessage"
      :confirm-text="confirmDialogButtonText"
      cancel-text="Annuler"
      :variant="confirmMode === 'deactivate' ? 'primary' : 'danger'"
      :loading="confirmLoading"
      @confirm="handleConfirmAction"
      @cancel="pendingItem = null"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  CreditCard,
  Plus,
  Search,
  X,
  Edit3,
  Trash2,
  Copy,
  Check,
  CheckCircle2,
  RefreshCw,
  Wallet,
  Smartphone,
  Banknote,
  Building2,
  ShoppingCart,
} from '@lucide/vue'
import apiClient from '../api/client'
import BaseModal from '../components/BaseModal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import { useToast } from '../composables/useToast'
import { formatNumber } from '../utils/formatters'

const toast = useToast()

const methods = ref([])
const loading = ref(false)
const submitting = ref(false)
const togglingId = ref(null)
const copiedId = ref(null)

const searchQuery = ref('')
const statusFilter = ref('all')

const showModal = ref(false)
const isEditing = ref(false)
const editingId = ref(null)

const form = ref({
  label: '',
  details: '',
  is_active: true,
})

const showConfirmDialog = ref(false)
const confirmMode = ref('delete')
const pendingItem = ref(null)
const confirmLoading = ref(false)

const presets = [
  {
    label: 'MVola (Telma)',
    shortName: 'MVola',
    icon: Smartphone,
    theme: 'theme-mvola',
    details: 'Numéro MVola : 034 XX XXX XX\nTitulaire : [Nom complet]\nValider via #111#',
  },
  {
    label: 'Orange Money',
    shortName: 'Orange Money',
    icon: Smartphone,
    theme: 'theme-orange',
    details: 'Numéro Orange Money : 032 XX XXX XX\nTitulaire : [Nom complet]\nValider via #144#',
  },
  {
    label: 'Airtel Money',
    shortName: 'Airtel Money',
    icon: Smartphone,
    theme: 'theme-airtel',
    details: 'Numéro Airtel Money : 033 XX XXX XX\nTitulaire : [Nom complet]\nValider via *436#',
  },
  {
    label: 'Espèces (En main propre)',
    shortName: 'Espèces',
    icon: Banknote,
    theme: 'theme-cash',
    details: 'Paiement en espèces lors de la remise de la licence / en main propre.',
  },
  {
    label: 'Virement Bancaire (BNI / BOA)',
    shortName: 'Banque',
    icon: Building2,
    theme: 'theme-bank',
    details: 'Banque : BNI Madagascar\nIBAN / RIB : 00004 00000 00000000000 00\nTitulaire : LICENCE PRO',
  },
]

const activeCount = computed(() => methods.value.filter((m) => m.is_active).length)
const inactiveCount = computed(() => methods.value.filter((m) => !m.is_active).length)
const totalSalesCount = computed(() =>
  methods.value.reduce((acc, m) => acc + (m.ventes_count || 0), 0)
)

const filteredMethods = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  return methods.value.filter((m) => {
    if (statusFilter.value === 'active' && !m.is_active) return false
    if (statusFilter.value === 'inactive' && m.is_active) return false
    if (!query) return true
    const labelMatch = (m.label || '').toLowerCase().includes(query)
    const detailsMatch = (m.details || '').toLowerCase().includes(query)
    return labelMatch || detailsMatch
  })
})

const confirmDialogTitle = computed(() => {
  return confirmMode.value === 'deactivate'
    ? 'Désactiver ce mode ?'
    : 'Supprimer ce mode de règlement ?'
})

const confirmDialogButtonText = computed(() => {
  return confirmMode.value === 'deactivate'
    ? 'Désactiver'
    : 'Supprimer définitivement'
})

const confirmDialogMessage = computed(() => {
  if (!pendingItem.value) return ''
  if (confirmMode.value === 'deactivate') {
    return `Ce mode est lié à ${formatNumber(pendingItem.value.ventes_count)} vente(s) existante(s) et ne peut pas être supprimé afin de préserver l'historique comptable. Souhaitez-vous le désactiver pour qu'il ne soit plus proposé ?`
  }
  return `Confirmez-vous la suppression définitive du mode « ${pendingItem.value.label} » ?`
})

async function fetchMethods() {
  loading.value = true
  try {
    const res = await apiClient.get('/ventes/methodes-paiement/')
    methods.value = res.data?.results ?? res.data ?? []
  } catch (err) {
    toast.error(err.response?.data?.error || 'Impossible de charger les modes de règlement.')
  } finally {
    loading.value = false
  }
}

function resetFilters() {
  searchQuery.value = ''
  statusFilter.value = 'all'
}

function openCreateModal() {
  isEditing.value = false
  editingId.value = null
  form.value = {
    label: '',
    details: '',
    is_active: true,
  }
  showModal.value = true
}

function openEditModal(item) {
  isEditing.value = true
  editingId.value = item.id
  form.value = {
    label: item.label,
    details: item.details || '',
    is_active: item.is_active,
  }
  showModal.value = true
}

function applyPreset(preset) {
  form.value.label = preset.label
  form.value.details = preset.details
  form.value.is_active = true
}

async function submitForm() {
  if (!form.value.label.trim()) return
  submitting.value = true
  try {
    if (isEditing.value && editingId.value) {
      await apiClient.put(`/ventes/methodes-paiement/${editingId.value}/`, form.value)
      toast.success(`Mode « ${form.value.label} » mis à jour.`)
    } else {
      await apiClient.post('/ventes/methodes-paiement/', form.value)
      toast.success(`Mode « ${form.value.label} » créé.`)
    }
    showModal.value = false
    await fetchMethods()
  } catch (err) {
    toast.error(
      err.response?.data?.error ||
        err.response?.data?.detail ||
        "Erreur lors de l'enregistrement du mode de règlement."
    )
  } finally {
    submitting.value = false
  }
}

async function toggleActive(item) {
  togglingId.value = item.id
  try {
    const res = await apiClient.post(`/ventes/methodes-paiement/${item.id}/toggle-active/`)
    item.is_active = res.data.is_active
    toast.success(`Mode « ${item.label} » ${item.is_active ? 'activé' : 'désactivé'}.`)
  } catch {
    try {
      const res = await apiClient.patch(`/ventes/methodes-paiement/${item.id}/`, {
        is_active: !item.is_active,
      })
      item.is_active = res.data.is_active
      toast.success(`Mode « ${item.label} » ${item.is_active ? 'activé' : 'désactivé'}.`)
    } catch (fallbackErr) {
      toast.error(fallbackErr.response?.data?.error || 'Erreur lors de la mise à jour du statut.')
    }
  } finally {
    togglingId.value = null
  }
}

function requestDelete(item) {
  if (item.ventes_count > 0) {
    if (!item.is_active) {
      toast.info(
        `« ${item.label} » est lié à ${formatNumber(item.ventes_count)} vente(s) et est déjà désactivé.`
      )
      return
    }
    pendingItem.value = item
    confirmMode.value = 'deactivate'
    showConfirmDialog.value = true
    return
  }

  pendingItem.value = item
  confirmMode.value = 'delete'
  showConfirmDialog.value = true
}

async function handleConfirmAction() {
  if (!pendingItem.value) return
  const target = pendingItem.value
  confirmLoading.value = true

  try {
    if (confirmMode.value === 'deactivate') {
      await toggleActive(target)
    } else {
      await apiClient.delete(`/ventes/methodes-paiement/${target.id}/`)
      toast.success(`Mode « ${target.label} » supprimé.`)
      await fetchMethods()
    }
    showConfirmDialog.value = false
    pendingItem.value = null
  } catch (err) {
    toast.error(err.response?.data?.error || 'Erreur lors de la suppression.')
  } finally {
    confirmLoading.value = false
  }
}

async function copyDetails(item) {
  if (!item.details) return
  try {
    await navigator.clipboard.writeText(item.details)
    copiedId.value = item.id
    toast.success(`Coordonnées « ${item.label} » copiées.`)
    setTimeout(() => {
      if (copiedId.value === item.id) copiedId.value = null
    }, 2200)
  } catch {
    toast.error('Impossible de copier dans le presse-papiers.')
  }
}

function getMethodTheme(label) {
  const l = (label || '').toLowerCase()
  if (l.includes('mvola')) return 'theme-mvola'
  if (l.includes('orange')) return 'theme-orange'
  if (l.includes('airtel')) return 'theme-airtel'
  if (l.includes('espèce') || l.includes('espece') || l.includes('cash')) return 'theme-cash'
  if (l.includes('virement') || l.includes('banque') || l.includes('bni') || l.includes('boa')) return 'theme-bank'
  return 'theme-default'
}

function getMethodIcon(label) {
  const l = (label || '').toLowerCase()
  if (l.includes('mvola') || l.includes('orange') || l.includes('airtel')) return Smartphone
  if (l.includes('espèce') || l.includes('espece') || l.includes('cash')) return Banknote
  if (l.includes('virement') || l.includes('banque') || l.includes('bni') || l.includes('boa')) return Building2
  return CreditCard
}

function getMethodTypeName(label) {
  const l = (label || '').toLowerCase()
  if (l.includes('mvola') || l.includes('orange') || l.includes('airtel')) return 'Mobile Money'
  if (l.includes('espèce') || l.includes('espece') || l.includes('cash')) return 'Paiement Espèces'
  if (l.includes('virement') || l.includes('banque') || l.includes('bni') || l.includes('boa')) return 'Virement Bancaire'
  return 'Canal de Paiement'
}

onMounted(() => {
  fetchMethods()
})
</script>

<style scoped>
.payments-view {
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

/* Single-Row Toolbar */
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
  padding: 0.8rem 1.1rem;
}

@media (max-width: 900px) {
  .toolbar {
    flex-wrap: wrap;
  }
  .search-box {
    flex: 1 1 100%;
    max-width: none;
  }
}

.search-box {
  position: relative;
  flex: 1;
  min-width: 220px;
  max-width: 440px;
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

.segmented-tabs {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.22rem;
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-full);
  flex-shrink: 0;
}

.pill-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.32rem 0.72rem;
  border: 1px solid transparent;
  border-radius: var(--radius-full);
  background: transparent;
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color var(--transition-fast), color var(--transition-fast), border-color var(--transition-fast);
}

.pill-btn:hover {
  color: var(--text-main);
}

.pill-btn.active {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.pill-count {
  font-size: 0.7rem;
  opacity: 0.85;
}

.toolbar-cta {
  flex-shrink: 0;
}

/* Methods Grid */
.methods-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
  gap: 1rem;
}

.method-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 1.15rem;
  gap: 0.9rem;
}

.method-card:hover {
  border-color: var(--border-default);
}

.method-card.card-inactive {
  opacity: 0.68;
}

.card-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.method-brand {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  min-width: 0;
}

.brand-avatar {
  width: 40px;
  height: 40px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 1px solid var(--border-subtle);
}

.brand-avatar.theme-mvola {
  background: var(--amber-soft);
  color: var(--amber-text);
  border-color: var(--amber-border);
}

.brand-avatar.theme-orange {
  background: rgba(249, 115, 22, 0.14);
  color: #fb923c;
  border-color: rgba(249, 115, 22, 0.3);
}

.brand-avatar.theme-airtel {
  background: var(--rose-soft);
  color: var(--rose-text);
  border-color: var(--rose-border);
}

.brand-avatar.theme-cash {
  background: var(--emerald-soft);
  color: var(--emerald-text);
  border-color: var(--emerald-border);
}

.brand-avatar.theme-bank {
  background: rgba(59, 130, 246, 0.14);
  color: #60a5fa;
  border-color: rgba(59, 130, 246, 0.3);
}

.brand-avatar.theme-default {
  background: var(--primary-soft);
  color: var(--primary-hover);
  border-color: var(--primary-border);
}

.brand-text {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  min-width: 0;
}

.method-label {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-type-badge {
  font-size: 11px;
  text-transform: uppercase;
  color: var(--text-muted);
  font-weight: 600;
  letter-spacing: 0.04em;
}

/* Status Toggle Pill */
.status-toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.24rem 0.65rem;
  border-radius: var(--radius-full);
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
  flex-shrink: 0;
  border: 1px solid transparent;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast);
}

.status-toggle-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.status-toggle-btn.toggle-on {
  background: var(--emerald-soft);
  color: var(--emerald-text);
  border-color: var(--emerald-border);
}

.status-toggle-btn.toggle-on:hover:not(:disabled) {
  background: rgba(16, 185, 129, 0.2);
}

.status-toggle-btn.toggle-off {
  background: var(--bg-surface-2);
  color: var(--text-secondary);
  border-color: var(--border-default);
}

.status-toggle-btn.toggle-off:hover:not(:disabled) {
  background: var(--bg-surface-3);
  color: var(--text-main);
}

.toggle-indicator {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-full);
  background: currentColor;
}

/* Details Box */
.method-details-box {
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 0.8rem 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.details-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.details-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.btn-copy-sm {
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  border-radius: var(--radius-xs);
  padding: 0.18rem 0.5rem;
  font-family: var(--font-sans);
  font-size: 0.7rem;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 0.28rem;
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast);
}

.btn-copy-sm:hover {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.details-text {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--text-secondary);
  white-space: pre-wrap;
  line-height: 1.5;
  margin: 0;
}

.details-empty {
  font-size: 0.76rem;
  color: var(--text-muted);
  font-style: italic;
  margin: 0;
}

/* Card Footer */
.card-footer-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  border-top: 1px solid var(--border-subtle);
  padding-top: 0.75rem;
}

.sales-counter {
  display: flex;
  align-items: center;
  gap: 0.35rem;
}

.text-main {
  color: var(--text-main);
}

.card-actions {
  display: flex;
  align-items: center;
  gap: 0.375rem;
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
  gap: 0.95rem;
}

.mb-0 {
  margin-bottom: 0;
}

.presets-group {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  padding: 0.75rem 0.85rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
}

.presets-label {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.presets-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
}

.preset-chip {
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  padding: 0.28rem 0.65rem;
  border-radius: var(--radius-full);
  font-family: var(--font-sans);
  font-size: 0.74rem;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 0.32rem;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.preset-chip:hover {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.checkbox-card {
  display: flex;
  align-items: flex-start;
  gap: 0.65rem;
  padding: 0.75rem 0.85rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.checkbox-native {
  width: 16px;
  height: 16px;
  margin-top: 0.15rem;
  accent-color: var(--primary);
  cursor: pointer;
  flex-shrink: 0;
}

.checkbox-text {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  font-size: 0.84rem;
  color: var(--text-main);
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
