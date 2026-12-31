<template>
  <div class="suppliers-view">
    <!-- KPI Summary Strip -->
    <div class="kpi-grid">
      <div class="card kpi-card">
        <div class="kpi-icon-box cyan">
          <Truck :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Total fournisseurs</span>
          <span class="kpi-value tabular-nums">{{ formatNumber(suppliers.length) }}</span>
        </div>
      </div>

      <div class="card kpi-card">
        <div class="kpi-icon-box emerald">
          <CheckCircle2 :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Fournisseurs actifs</span>
          <span class="kpi-value text-emerald tabular-nums">{{ formatNumber(activeCount) }}</span>
        </div>
      </div>

      <div class="card kpi-card">
        <div class="kpi-icon-box amber">
          <ShoppingCart :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Commandes rattachées</span>
          <span class="kpi-value text-amber tabular-nums">{{ formatNumber(totalSalesCount) }}</span>
        </div>
      </div>

      <div class="card kpi-card">
        <div class="kpi-icon-box violet">
          <Award :size="18" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">Fournisseur top</span>
          <span class="kpi-value text-violet kpi-truncate" :title="topSupplierName">
            {{ topSupplierName }}
          </span>
        </div>
      </div>
    </div>

    <!-- Single-Row Toolbar -->
    <div class="card toolbar">
      <div class="search-box">
        <Search :size="16" class="search-icon" />
        <input
          id="supplier-search"
          v-model="searchQuery"
          name="supplier-search"
          type="text"
          class="form-input search-input"
          placeholder="Rechercher par nom (Kinguin, G2A), contact ou notes..."
          aria-label="Rechercher un fournisseur"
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
          class="seg-btn"
          :class="{ active: statusFilter === 'all' }"
          @click="statusFilter = 'all'"
        >
          <span>Tous</span>
          <span class="seg-count tabular-nums">{{ suppliers.length }}</span>
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="statusFilter === 'active'"
          class="seg-btn"
          :class="{ active: statusFilter === 'active' }"
          @click="statusFilter = 'active'"
        >
          <span>Actifs</span>
          <span class="seg-count tabular-nums">{{ activeCount }}</span>
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="statusFilter === 'inactive'"
          class="seg-btn"
          :class="{ active: statusFilter === 'inactive' }"
          @click="statusFilter = 'inactive'"
        >
          <span>Inactifs</span>
          <span class="seg-count tabular-nums">{{ inactiveCount }}</span>
        </button>
      </div>

      <button type="button" class="btn btn-primary toolbar-cta" @click="openCreateModal">
        <Plus :size="16" />
        <span>Nouveau Fournisseur</span>
      </button>
    </div>

    <!-- Skeleton Loading State -->
    <div v-if="loading" class="suppliers-grid" aria-busy="true" aria-label="Chargement des fournisseurs">
      <div v-for="n in 6" :key="n" class="card supplier-card">
        <div class="card-header-row">
          <div class="supplier-brand">
            <span class="skeleton-bar" style="width: 40px; height: 40px; border-radius: 10px; flex-shrink: 0;"></span>
            <div style="display: flex; flex-direction: column; gap: 0.4rem;">
              <span class="skeleton-bar" style="width: 120px; height: 14px;"></span>
              <span class="skeleton-bar" style="width: 85px; height: 11px;"></span>
            </div>
          </div>
          <span class="skeleton-bar" style="width: 66px; height: 24px; border-radius: 9999px;"></span>
        </div>
        <div class="supplier-body-box">
          <span class="skeleton-bar" style="width: 90%; height: 12px;"></span>
          <span class="skeleton-bar" style="width: 68%; height: 12px;"></span>
        </div>
        <div class="card-footer-row">
          <span class="skeleton-bar" style="width: 90px; height: 12px;"></span>
          <span class="skeleton-bar" style="width: 150px; height: 30px; border-radius: 8px;"></span>
        </div>
      </div>
    </div>

    <!-- Suppliers Grid -->
    <div v-else-if="filteredSuppliers.length" class="suppliers-grid">
      <div
        v-for="item in filteredSuppliers"
        :key="item.id"
        class="card supplier-card animate-fade"
        :class="{ 'card-inactive': !item.is_active }"
      >
        <div class="card-header-row">
          <div class="supplier-brand">
            <div class="brand-avatar" :class="getAvatarClass(item.nom)">
              <span>{{ getInitials(item.nom) }}</span>
            </div>
            <div class="brand-text">
              <h3 class="supplier-name" :title="item.nom">{{ item.nom }}</h3>
              <span class="supplier-date">Ajouté le {{ formatDate(item.created_at) }}</span>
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
            <span>{{ item.is_active ? 'Actif' : 'Inactif' }}</span>
          </button>
        </div>

        <div class="supplier-body-box">
          <div v-if="item.site_web" class="info-row">
            <span class="info-lbl">
              <Globe :size="13" />
              <span>Portail</span>
            </span>
            <div class="link-actions">
              <a
                v-if="safeHttpUrl(item.site_web)"
                :href="safeHttpUrl(item.site_web)"
                target="_blank"
                rel="noopener noreferrer"
                class="link-anchor"
                :title="item.site_web"
              >
                <span>{{ cleanUrlDisplay(item.site_web) }}</span>
                <ExternalLink :size="11" class="flex-shrink-0" />
              </a>
              <span v-else class="contact-val" :title="item.site_web">{{ item.site_web }}</span>
              <button
                type="button"
                class="btn-copy-mini"
                title="Copier le lien"
                aria-label="Copier le lien du site"
                @click="copyText(item.site_web, 'Lien copié dans le presse-papiers.')"
              >
                <Copy :size="11" />
              </button>
            </div>
          </div>

          <div v-if="item.contact" class="info-row">
            <span class="info-lbl">
              <MessageSquare :size="13" />
              <span>Contact</span>
            </span>
            <div class="link-actions">
              <span class="contact-val" :title="item.contact">{{ item.contact }}</span>
              <button
                type="button"
                class="btn-copy-mini"
                title="Copier le contact"
                aria-label="Copier le contact"
                @click="copyText(item.contact, 'Contact copié dans le presse-papiers.')"
              >
                <Copy :size="11" />
              </button>
            </div>
          </div>

          <div v-if="item.notes" class="notes-box">
            <span class="notes-lbl">Notes &amp; conditions</span>
            <p class="notes-text">{{ item.notes }}</p>
          </div>

          <div v-if="!item.site_web && !item.contact && !item.notes" class="empty-info-msg">
            Aucune coordonnée ou lien enregistré.
          </div>
        </div>

        <div class="card-footer-row">
          <div class="sales-counter" :title="`${item.ventes_count || 0} commande(s) rattachée(s)`">
            <ShoppingCart :size="13" class="text-muted" />
            <span class="text-xs text-secondary tabular-nums">
              <strong class="text-main">{{ formatNumber(item.ventes_count || 0) }}</strong>
              {{ item.ventes_count === 1 ? 'commande' : 'commandes' }}
            </span>
          </div>

          <div class="card-actions">
            <button
              v-if="suppliers.length > 1"
              type="button"
              class="btn btn-secondary btn-xs btn-merge"
              title="Fusionner ce fournisseur vers un autre"
              @click="openMergeModal(item)"
            >
              <GitMerge :size="12" />
              <span>Fusionner</span>
            </button>

            <button
              type="button"
              class="btn btn-secondary btn-xs"
              title="Modifier ce fournisseur"
              @click="openEditModal(item)"
            >
              <Edit3 :size="12" />
              <span>Modifier</span>
            </button>

            <button
              type="button"
              class="btn-icon btn-danger-icon"
              title="Supprimer ce fournisseur"
              :aria-label="`Supprimer ${item.nom}`"
              @click="confirmDelete(item)"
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
        <Truck :size="28" class="text-muted" />
      </div>
      <h3>Aucun fournisseur trouvé</h3>
      <p v-if="searchQuery || statusFilter !== 'all'" class="text-secondary text-sm">
        Aucun résultat pour ces critères. Essayez de réinitialiser vos filtres.
      </p>
      <p v-else class="text-secondary text-sm">
        Enregistrez vos fournisseurs (Kinguin, G2A, etc.) pour tracer chaque commande de licence.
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
          <span>Créer un fournisseur</span>
        </button>
      </div>
    </div>

    <!-- Modal: Create / Edit Supplier -->
    <BaseModal
      v-model="showModal"
      :title="isEditing ? 'Modifier le fournisseur' : 'Nouveau fournisseur'"
      :subtitle="
        isEditing
          ? 'Mise à jour des coordonnées et informations.'
          : 'Ajoutez une source d\'approvisionnement pour vos licences.'
      "
      size="md"
      :persistent="submitting"
    >
      <form id="supplier-form" class="modal-form" @submit.prevent="submitForm">
        <div v-if="!isEditing" class="presets-group">
          <span class="presets-label">Modèles rapides en 1 clic</span>
          <div class="presets-row">
            <button
              v-for="preset in presets"
              :key="preset.nom"
              type="button"
              class="preset-chip"
              :disabled="suppliers.some((s) => s.nom.toLowerCase() === preset.nom.toLowerCase())"
              @click="applyPreset(preset)"
            >
              <component :is="preset.icon" :size="12" />
              <span>{{ preset.nom }}</span>
            </button>
          </div>
        </div>

        <div class="form-group mb-0">
          <label for="supplier-nom" class="form-label">Nom du fournisseur *</label>
          <input
            id="supplier-nom"
            v-model="form.nom"
            name="nom"
            type="text"
            class="form-input"
            placeholder="Ex: Kinguin, G2A, Eneba, Grossiste Local..."
            required
            :disabled="submitting"
          />
        </div>

        <div class="form-group mb-0">
          <label for="supplier-contact" class="form-label">Contact / Référence</label>
          <input
            id="supplier-contact"
            v-model="form.contact"
            name="contact"
            type="text"
            class="form-input"
            placeholder="Ex: WhatsApp +33..., Telegram @fournisseur, support@..."
            :disabled="submitting"
          />
          <span class="form-hint">Numéro, Telegram ou email du commercial ou support vendeur.</span>
        </div>

        <div class="form-group mb-0">
          <label for="supplier-site-web" class="form-label">Site web / Portail d'achat</label>
          <input
            id="supplier-site-web"
            v-model="form.site_web"
            name="site_web"
            type="text"
            class="form-input"
            placeholder="Ex: https://www.kinguin.net ou https://www.g2a.com"
            :disabled="submitting"
          />
          <span class="form-hint">Lien direct vers la boutique pour acheter les clés en 1 clic.</span>
        </div>

        <div class="form-group mb-0">
          <label for="supplier-notes" class="form-label">Notes &amp; conditions de garantie</label>
          <textarea
            id="supplier-notes"
            v-model="form.notes"
            name="notes"
            rows="3"
            class="form-textarea text-sm"
            placeholder="Ex: Clé livrée instantanément par email. Garantie 7 jours."
            :disabled="submitting"
          ></textarea>
        </div>

        <label for="supplier-is-active" class="checkbox-card">
          <input
            id="supplier-is-active"
            v-model="form.is_active"
            name="is_active"
            type="checkbox"
            class="checkbox-native"
            :disabled="submitting"
          />
          <span class="checkbox-text">
            <strong>Fournisseur actif</strong>
            <span class="text-xs text-muted">Proposé immédiatement lors de l'enregistrement d'une vente.</span>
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
          form="supplier-form"
          class="btn btn-primary"
          :disabled="submitting || !form.nom.trim()"
        >
          <RefreshCw v-if="submitting" :size="14" class="spin-icon" />
          <span>{{ isEditing ? 'Mettre à jour' : 'Créer le fournisseur' }}</span>
        </button>
      </template>
    </BaseModal>

    <!-- Modal: Merge Supplier -->
    <BaseModal
      v-model="showMergeModal"
      title="Fusionner un fournisseur"
      subtitle="Transférez l'historique vers un autre fournisseur avant suppression."
      size="md"
      :persistent="merging"
      @close="closeMergeModal"
    >
      <form v-if="mergeSourceItem" id="merge-form" class="modal-form" @submit.prevent="executeMerge">
        <div class="merge-source-box">
          <span class="merge-source-label">Fournisseur à fusionner (sera supprimé)</span>
          <div class="merge-source-info">
            <strong>{{ mergeSourceItem.nom }}</strong>
            <span class="badge badge-neutral tabular-nums">
              {{ formatNumber(mergeSourceItem.ventes_count || 0) }}
              {{ mergeSourceItem.ventes_count === 1 ? 'commande' : 'commandes' }}
            </span>
          </div>
        </div>

        <div class="form-group mb-0">
          <label for="merge-target-select" class="form-label">Fournisseur cible (à conserver) *</label>
          <select
            id="merge-target-select"
            v-model="mergeTargetId"
            name="target_id"
            class="form-select"
            required
            :disabled="merging"
          >
            <option value="" disabled>Sélectionner un fournisseur cible...</option>
            <option
              v-for="target in mergeTargetOptions"
              :key="target.id"
              :value="target.id"
            >
              {{ target.nom }} ({{ target.ventes_count || 0 }}
              {{ target.ventes_count === 1 ? 'commande' : 'commandes' }}{{ !target.is_active ? ' — Inactif' : '' }})
            </option>
          </select>
        </div>

        <div class="merge-notice-box">
          <AlertCircle :size="16" class="text-amber flex-shrink-0" />
          <span>
            Toutes les ventes et commandes rattachées à <strong>« {{ mergeSourceItem.nom }} »</strong>
            seront transférées vers le fournisseur cible sélectionné. Le doublon sera ensuite supprimé définitivement.
          </span>
        </div>

        <div v-if="mergeError" class="error-banner" role="alert">
          <AlertCircle :size="15" class="flex-shrink-0" />
          <span>{{ mergeError }}</span>
        </div>
      </form>

      <template #footer>
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="merging"
          @click="closeMergeModal"
        >
          Annuler
        </button>
        <button
          type="submit"
          form="merge-form"
          class="btn btn-primary"
          :disabled="merging || !mergeTargetId"
        >
          <RefreshCw v-if="merging" :size="14" class="spin-icon" />
          <GitMerge v-else :size="14" />
          <span>{{ merging ? 'Fusion en cours...' : 'Confirmer la fusion' }}</span>
        </button>
      </template>
    </BaseModal>

    <!-- ConfirmDialog: Delete Supplier -->
    <ConfirmDialog
      v-model="showDeleteConfirm"
      title="Confirmer la suppression"
      :message="deleteMessage"
      confirm-text="Supprimer définitivement"
      cancel-text="Annuler"
      variant="danger"
      :loading="deleting"
      @confirm="executeDelete"
      @cancel="deleteModalItem = null"
    >
      <div v-if="deleteModalItem?.ventes_count > 0" class="delete-warning-box">
        <AlertCircle :size="16" class="text-amber flex-shrink-0" />
        <div class="delete-warning-content">
          <span>
            Ce fournisseur est rattaché à
            <strong>{{ formatNumber(deleteModalItem.ventes_count) }} vente(s)</strong>.
            La suppression sera refusée pour préserver l'historique comptable. Privilégiez sa désactivation ou sa fusion.
          </span>
          <button
            type="button"
            class="btn btn-secondary btn-xs btn-merge-shortcut"
            :disabled="suppliers.length <= 1"
            :title="
              suppliers.length <= 1
                ? 'Aucun autre fournisseur disponible pour la fusion'
                : 'Fusionner vers un autre fournisseur'
            "
            @click="switchDeleteToMerge"
          >
            <GitMerge :size="13" />
            <span>Fusionner vers un autre fournisseur</span>
          </button>
        </div>
      </div>
    </ConfirmDialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  Truck,
  Plus,
  Search,
  X,
  Edit3,
  Trash2,
  GitMerge,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  ShoppingCart,
  Award,
  Globe,
  MessageSquare,
  ExternalLink,
  Copy,
  Crown,
  Gamepad2,
  Zap,
  Shield,
  Building,
} from '@lucide/vue'
import apiClient from '../api/client'
import BaseModal from '../components/BaseModal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import { useToast } from '../composables/useToast'
import { formatNumber, safeHttpUrl } from '../utils/formatters'

const toast = useToast()

const suppliers = ref([])
const loading = ref(false)
const searchQuery = ref('')
const statusFilter = ref('all')

const showModal = ref(false)
const isEditing = ref(false)
const editingId = ref(null)
const submitting = ref(false)
const togglingId = ref(null)

const form = ref({
  nom: '',
  contact: '',
  site_web: '',
  notes: '',
  is_active: true,
})

const showDeleteConfirm = ref(false)
const deleteModalItem = ref(null)
const deleting = ref(false)

const showMergeModal = ref(false)
const mergeSourceItem = ref(null)
const mergeTargetId = ref('')
const merging = ref(false)
const mergeError = ref('')

const presets = [
  { nom: 'Kinguin', icon: Crown, site_web: 'https://www.kinguin.net', contact: 'Support Kinguin', notes: 'Achat de clés numériques en instantané.' },
  { nom: 'G2A', icon: Gamepad2, site_web: 'https://www.g2a.com', contact: 'Marketplace G2A', notes: 'Garantie de clé valide, livraison immédiate.' },
  { nom: 'Eneba', icon: Zap, site_web: 'https://www.eneba.com', contact: 'Support Eneba', notes: 'Clés globales / Europe.' },
  { nom: 'Gamivo', icon: Shield, site_web: 'https://www.gamivo.com', contact: 'Support Gamivo', notes: 'Bon prix sur packs Office & Windows.' },
  { nom: 'Grossiste Local', icon: Building, site_web: '', contact: 'WhatsApp / Tél', notes: 'Fournisseur partenaire direct en local.' },
]

const activeCount = computed(() => suppliers.value.filter((s) => s.is_active).length)
const inactiveCount = computed(() => suppliers.value.filter((s) => !s.is_active).length)
const totalSalesCount = computed(() =>
  suppliers.value.reduce((acc, curr) => acc + (curr.ventes_count || 0), 0)
)

const topSupplierName = computed(() => {
  if (!suppliers.value.length) return 'Aucun'
  const sorted = [...suppliers.value].sort((a, b) => (b.ventes_count || 0) - (a.ventes_count || 0))
  if ((sorted[0].ventes_count || 0) === 0) return sorted[0].nom
  return `${sorted[0].nom} (${formatNumber(sorted[0].ventes_count)})`
})

const mergeTargetOptions = computed(() => {
  if (!mergeSourceItem.value) return []
  return suppliers.value.filter((s) => s.id !== mergeSourceItem.value.id)
})

const deleteMessage = computed(() => {
  if (!deleteModalItem.value) return ''
  return `Êtes-vous certain de vouloir supprimer définitivement le fournisseur « ${deleteModalItem.value.nom} » ?`
})

const filteredSuppliers = computed(() => {
  let list = suppliers.value

  if (statusFilter.value === 'active') {
    list = list.filter((s) => s.is_active)
  } else if (statusFilter.value === 'inactive') {
    list = list.filter((s) => !s.is_active)
  }

  const q = searchQuery.value.toLowerCase().trim()
  if (q) {
    list = list.filter(
      (s) =>
        (s.nom || '').toLowerCase().includes(q) ||
        (s.contact && s.contact.toLowerCase().includes(q)) ||
        (s.site_web && s.site_web.toLowerCase().includes(q)) ||
        (s.notes && s.notes.toLowerCase().includes(q))
    )
  }

  return list
})

async function fetchSuppliers() {
  loading.value = true
  try {
    const res = await apiClient.get('/ventes/fournisseurs/')
    suppliers.value = res.data?.results ?? res.data ?? []
  } catch (err) {
    toast.error(err.response?.data?.error || 'Impossible de charger la liste des fournisseurs.')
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
    nom: '',
    contact: '',
    site_web: '',
    notes: '',
    is_active: true,
  }
  showModal.value = true
}

function openEditModal(item) {
  isEditing.value = true
  editingId.value = item.id
  form.value = {
    nom: item.nom || '',
    contact: item.contact || '',
    site_web: item.site_web || '',
    notes: item.notes || '',
    is_active: item.is_active !== false,
  }
  showModal.value = true
}

function applyPreset(preset) {
  form.value.nom = preset.nom
  form.value.site_web = preset.site_web || ''
  form.value.contact = preset.contact || ''
  form.value.notes = preset.notes || ''
}

async function submitForm() {
  if (!form.value.nom.trim()) return

  submitting.value = true
  try {
    if (isEditing.value) {
      await apiClient.put(`/ventes/fournisseurs/${editingId.value}/`, form.value)
      toast.success(`Fournisseur « ${form.value.nom} » mis à jour.`)
    } else {
      await apiClient.post('/ventes/fournisseurs/', form.value)
      toast.success(`Fournisseur « ${form.value.nom} » créé.`)
    }
    showModal.value = false
    await fetchSuppliers()
  } catch (err) {
    const backendMsg =
      err.response?.data?.nom?.[0] ||
      err.response?.data?.error ||
      "Erreur lors de l'enregistrement du fournisseur."
    toast.error(backendMsg)
  } finally {
    submitting.value = false
  }
}

async function toggleActive(item) {
  togglingId.value = item.id
  try {
    const res = await apiClient.post(`/ventes/fournisseurs/${item.id}/toggle-active/`)
    item.is_active = res.data.is_active
    toast.success(`Fournisseur « ${item.nom} » ${item.is_active ? 'activé' : 'désactivé'}.`)
  } catch (err) {
    toast.error(err.response?.data?.error || 'Erreur lors du changement de statut.')
  } finally {
    togglingId.value = null
  }
}

function confirmDelete(item) {
  deleteModalItem.value = item
  showDeleteConfirm.value = true
}

function openMergeModal(item) {
  mergeSourceItem.value = item
  mergeTargetId.value = ''
  mergeError.value = ''
  showMergeModal.value = true
}

function closeMergeModal() {
  showMergeModal.value = false
  mergeSourceItem.value = null
  mergeTargetId.value = ''
  mergeError.value = ''
}

function switchDeleteToMerge() {
  if (!deleteModalItem.value || suppliers.value.length <= 1) return
  const item = deleteModalItem.value
  showDeleteConfirm.value = false
  deleteModalItem.value = null
  openMergeModal(item)
}

async function executeMerge() {
  if (!mergeSourceItem.value || !mergeTargetId.value) return
  merging.value = true
  mergeError.value = ''

  try {
    const sourceName = mergeSourceItem.value.nom
    const res = await apiClient.post(`/fournisseurs/${mergeSourceItem.value.id}/merge/`, {
      target_id: Number(mergeTargetId.value),
    })
    const successMsg = res.data?.message || `Fournisseur « ${sourceName} » fusionné avec succès.`
    closeMergeModal()
    await fetchSuppliers()
    toast.success(successMsg)
  } catch (err) {
    mergeError.value =
      err.response?.data?.error ||
      err.response?.data?.detail ||
      'Impossible de fusionner ce fournisseur.'
  } finally {
    merging.value = false
  }
}

async function executeDelete() {
  if (!deleteModalItem.value) return
  const item = deleteModalItem.value
  deleting.value = true

  try {
    await apiClient.delete(`/ventes/fournisseurs/${item.id}/`)
    toast.success(`Fournisseur « ${item.nom} » supprimé.`)
    showDeleteConfirm.value = false
    deleteModalItem.value = null
    await fetchSuppliers()
  } catch (err) {
    toast.error(err.response?.data?.error || 'Impossible de supprimer ce fournisseur.')
  } finally {
    deleting.value = false
  }
}

async function copyText(val, successMsg) {
  if (!val) return
  try {
    await navigator.clipboard.writeText(val)
    toast.success(successMsg || 'Copié dans le presse-papiers.')
  } catch {
    toast.error('Impossible de copier dans le presse-papiers.')
  }
}

function cleanUrlDisplay(url) {
  if (!url) return ''
  return url.replace(/^https?:\/\/(www\.)?/i, '').replace(/\/$/, '')
}

function getInitials(name) {
  if (!name) return 'FR'
  return name.slice(0, 2).toUpperCase()
}

function getAvatarClass(name) {
  const code = (name || '').charCodeAt(0) || 0
  const variants = ['avatar-cyan', 'avatar-emerald', 'avatar-amber', 'avatar-violet', 'avatar-blue']
  return variants[code % variants.length]
}

function formatDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  })
}

onMounted(() => {
  fetchSuppliers()
})
</script>

<style scoped>
.suppliers-view {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

/* KPI Strip */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1rem;
}

@media (max-width: 1024px) {
  .kpi-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 560px) {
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

.kpi-icon-box.violet {
  background: rgba(139, 92, 246, 0.14);
  color: #a78bfa;
  border-color: rgba(139, 92, 246, 0.28);
}

.text-violet {
  color: #a78bfa;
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

/* Single-Row Toolbar */
.toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.85rem;
  padding: 0.8rem 1.1rem;
}

@media (max-width: 960px) {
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

.seg-btn {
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

.seg-btn:hover {
  color: var(--text-main);
}

.seg-btn.active {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.seg-count {
  font-size: 0.7rem;
  opacity: 0.85;
}

.toolbar-cta {
  flex-shrink: 0;
}

/* Suppliers Grid */
.suppliers-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 1rem;
}

.supplier-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 0.9rem;
  padding: 1.15rem;
}

.supplier-card:hover {
  border-color: var(--border-default);
}

.card-inactive {
  opacity: 0.68;
}

.card-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
}

.supplier-brand {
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
  font-weight: 700;
  font-size: 0.92rem;
  flex-shrink: 0;
  border: 1px solid transparent;
}

.avatar-cyan { background: var(--primary-soft); color: var(--primary-hover); border-color: var(--primary-border); }
.avatar-emerald { background: var(--emerald-soft); color: var(--emerald-text); border-color: var(--emerald-border); }
.avatar-amber { background: var(--amber-soft); color: var(--amber-text); border-color: var(--amber-border); }
.avatar-violet { background: rgba(139, 92, 246, 0.14); color: #a78bfa; border-color: rgba(139, 92, 246, 0.28); }
.avatar-blue { background: rgba(59, 130, 246, 0.14); color: #60a5fa; border-color: rgba(59, 130, 246, 0.28); }

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.supplier-name {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.supplier-date {
  font-size: 0.72rem;
  color: var(--text-muted);
}

/* Status Toggle Pill */
.status-toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.24rem 0.62rem;
  border-radius: var(--radius-full);
  border: 1px solid transparent;
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast);
}

.status-toggle-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.toggle-on {
  background: var(--emerald-soft);
  color: var(--emerald-text);
  border-color: var(--emerald-border);
}

.toggle-on:hover:not(:disabled) {
  background: rgba(16, 185, 129, 0.2);
}

.toggle-off {
  background: var(--bg-surface-2);
  color: var(--text-secondary);
  border-color: var(--border-default);
}

.toggle-off:hover:not(:disabled) {
  background: var(--bg-surface-3);
  color: var(--text-main);
}

.toggle-indicator {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-full);
  background: currentColor;
}

/* Card Body */
.supplier-body-box {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 0.8rem 0.85rem;
}

.info-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  font-size: 0.8rem;
}

.info-lbl {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  color: var(--text-muted);
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  flex-shrink: 0;
}

.link-actions {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  min-width: 0;
}

.link-anchor {
  display: inline-flex;
  align-items: center;
  gap: 0.28rem;
  color: var(--primary-hover);
  text-decoration: none;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.link-anchor:hover {
  text-decoration: underline;
}

.contact-val {
  color: var(--text-main);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.btn-copy-mini {
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  width: 22px;
  height: 22px;
  border-radius: var(--radius-xs);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast);
}

.btn-copy-mini:hover {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.notes-box {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  border-top: 1px solid var(--border-subtle);
  padding-top: 0.55rem;
}

.notes-lbl {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.notes-text {
  font-size: 0.78rem;
  color: var(--text-secondary);
  line-height: 1.45;
  margin: 0;
  white-space: pre-wrap;
}

.empty-info-msg {
  font-size: 0.76rem;
  color: var(--text-muted);
  font-style: italic;
  text-align: center;
  padding: 0.35rem 0;
}

/* Card Footer */
.card-footer-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border-subtle);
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

.btn-merge:hover:not(:disabled) {
  border-color: rgba(139, 92, 246, 0.45);
  color: #c4b5fd;
  background: rgba(139, 92, 246, 0.12);
}

.btn-danger-icon:hover:not(:disabled) {
  background: var(--rose-soft);
  border-color: var(--rose-border);
  color: var(--rose-text);
}

/* Modal Forms */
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
  display: inline-flex;
  align-items: center;
  gap: 0.32rem;
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  padding: 0.28rem 0.65rem;
  border-radius: var(--radius-full);
  font-family: var(--font-sans);
  font-size: 0.74rem;
  font-weight: 600;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.preset-chip:hover:not(:disabled) {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.preset-chip:disabled {
  opacity: 0.4;
  cursor: not-allowed;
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

/* Merge Modal */
.merge-source-box {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 0.8rem 0.95rem;
}

.merge-source-label {
  font-size: 11px;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.merge-source-info {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  color: var(--text-main);
  font-size: 0.92rem;
}

.merge-notice-box {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  color: var(--amber-text);
  padding: 0.75rem 0.85rem;
  border-radius: var(--radius-sm);
  font-size: 0.8rem;
  line-height: 1.45;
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

/* Delete Warning inside ConfirmDialog */
.delete-warning-box {
  display: flex;
  align-items: flex-start;
  gap: 0.6rem;
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  color: var(--amber-text);
  padding: 0.75rem 0.85rem;
  border-radius: var(--radius-sm);
  font-size: 0.8rem;
  line-height: 1.45;
}

.delete-warning-content {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.btn-merge-shortcut {
  align-self: flex-start;
  border-color: rgba(139, 92, 246, 0.45);
  color: #c4b5fd;
  background: rgba(139, 92, 246, 0.12);
}

.btn-merge-shortcut:hover:not(:disabled) {
  background: rgba(139, 92, 246, 0.22);
  border-color: rgba(139, 92, 246, 0.65);
  color: #ede9fe;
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
