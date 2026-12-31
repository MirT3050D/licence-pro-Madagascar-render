<template>
  <div class="clients-view">
    <!-- Compact Single-Row Toolbar -->
    <div class="card toolbar-card">
      <div class="toolbar-row">
        <div class="search-box">
          <label for="clients-search" class="sr-only">Rechercher un client</label>
          <Search :size="15" class="search-icon" aria-hidden="true" />
          <input
            id="clients-search"
            name="search"
            v-model="searchQuery"
            @input="onSearchInput"
            type="text"
            class="form-input search-input"
            placeholder="Rechercher par nom ou téléphone..."
          />
          <button
            v-if="searchQuery"
            type="button"
            class="btn-clear-search"
            aria-label="Effacer la recherche"
            @click="clearSearch"
          >
            <X :size="13" />
          </button>
        </div>

        <MultiSelectDropdown
          v-model="selectedProvenances"
          :options="provenanceOptions"
          label="Provenances"
          placeholder="Toutes provenances"
          :icon="Globe"
          compact
          @change="onProvenancesChange"
        />

        <div class="sort-control">
          <label for="clients-sort" class="sort-label">
            <SlidersHorizontal :size="13" aria-hidden="true" />
            <span>Trier</span>
          </label>
          <select
            id="clients-sort"
            name="sort"
            v-model="sortSelectValue"
            class="form-select sort-select"
            @change="onSortSelectChange"
          >
            <option value="nom-asc">Nom (A → Z)</option>
            <option value="nom-desc">Nom (Z → A)</option>
            <option value="total-desc">Total cumulé (décroissant)</option>
            <option value="total-asc">Total cumulé (croissant)</option>
            <option value="ventes-desc">Ventes (décroissant)</option>
            <option value="ventes-asc">Ventes (croissant)</option>
            <option value="provenance-asc">Provenance (A → Z)</option>
            <option value="created_at-desc">Plus récents</option>
            <option value="created_at-asc">Plus anciens</option>
          </select>
        </div>

        <button
          v-if="hasActiveFilters"
          type="button"
          class="btn btn-ghost btn-sm"
          title="Réinitialiser tous les filtres"
          @click="resetFilters"
        >
          <RotateCcw :size="13" />
          <span>Réinitialiser</span>
        </button>

        <div class="toolbar-actions">
          <router-link to="/provenances" class="btn btn-secondary btn-sm">
            <Share2 :size="14" />
            <span>Canaux</span>
          </router-link>
          <button type="button" class="btn btn-primary btn-sm" @click="openCreateModal">
            <Plus :size="15" />
            <span>Nouveau Client</span>
          </button>
        </div>
      </div>

      <!-- Active Filter Pills (shown only when filtered) -->
      <div v-if="hasActiveFilters" class="active-filters-bar">
        <span class="text-xs text-muted">Filtres actifs :</span>
        <div class="active-pills-wrap">
          <span
            v-for="pId in selectedProvenances"
            :key="'pill-c-' + pId"
            class="active-filter-pill"
            :style="{
              borderColor: getProvenanceStyle(getProvenanceLabel(pId)).border,
              color: getProvenanceStyle(getProvenanceLabel(pId)).text,
              backgroundColor: getProvenanceStyle(getProvenanceLabel(pId)).bg
            }"
          >
            <span
              class="pill-dot"
              :style="{ backgroundColor: getProvenanceStyle(getProvenanceLabel(pId)).dot }"
            ></span>
            <span>{{ getProvenanceLabel(pId) }}</span>
            <button
              type="button"
              class="pill-remove-btn"
              :aria-label="'Retirer le filtre ' + getProvenanceLabel(pId)"
              @click="removeProvenanceFilter(pId)"
            >
              <X :size="11" />
            </button>
          </span>

          <span v-if="searchQuery.trim()" class="active-filter-pill">
            <span>Recherche : <strong>{{ searchQuery.trim() }}</strong></span>
            <button
              type="button"
              class="pill-remove-btn"
              aria-label="Retirer la recherche"
              @click="clearSearch"
            >
              <X :size="11" />
            </button>
          </span>
        </div>
      </div>
    </div>

    <!-- Clients Table -->
    <div class="table-container">
      <table class="data-table clients-table">
        <thead>
          <tr>
            <th class="sortable-th col-client" @click="toggleSort('nom')" title="Trier par nom">
              <div class="th-content">
                <span>Client</span>
                <ArrowUp v-if="currentSort.field === 'nom' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                <ArrowDown v-else-if="currentSort.field === 'nom' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                <ArrowUpDown v-else :size="12" class="sort-idle" />
              </div>
            </th>
            <th class="col-phone">Téléphone</th>
            <th class="sortable-th col-prov" @click="toggleSort('provenance')" title="Trier par provenance">
              <div class="th-content">
                <span>Provenance</span>
                <ArrowUp v-if="currentSort.field === 'provenance' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                <ArrowDown v-else-if="currentSort.field === 'provenance' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                <ArrowUpDown v-else :size="12" class="sort-idle" />
              </div>
            </th>
            <th class="sortable-th col-ventes text-right" @click="toggleSort('ventes')" title="Trier par nombre de ventes">
              <div class="th-content justify-end">
                <span>Ventes</span>
                <ArrowUp v-if="currentSort.field === 'ventes' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                <ArrowDown v-else-if="currentSort.field === 'ventes' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                <ArrowUpDown v-else :size="12" class="sort-idle" />
              </div>
            </th>
            <th class="sortable-th col-total text-right" @click="toggleSort('total')" title="Trier par total cumulé">
              <div class="th-content justify-end">
                <span>Total cumulé</span>
                <ArrowUp v-if="currentSort.field === 'total' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                <ArrowDown v-else-if="currentSort.field === 'total' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                <ArrowUpDown v-else :size="12" class="sort-idle" />
              </div>
            </th>
            <th class="sortable-th col-date" @click="toggleSort('created_at')" title="Trier par date d'inscription">
              <div class="th-content">
                <span>Inscrit le</span>
                <ArrowUp v-if="currentSort.field === 'created_at' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                <ArrowDown v-else-if="currentSort.field === 'created_at' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                <ArrowUpDown v-else :size="12" class="sort-idle" />
              </div>
            </th>
            <th class="col-actions sticky-actions-col text-right">Actions</th>
          </tr>
        </thead>

        <tbody v-if="loading">
          <tr v-for="n in 6" :key="'skel-client-' + n" class="skeleton-row">
            <td><span class="skeleton-bar" style="width: 65%; height: 14px;"></span></td>
            <td><span class="skeleton-bar" style="width: 70%; height: 13px;"></span></td>
            <td><span class="skeleton-bar" style="width: 72px; height: 20px; border-radius: 9999px;"></span></td>
            <td class="text-right"><span class="skeleton-bar skel-right" style="width: 28px; height: 14px;"></span></td>
            <td class="text-right"><span class="skeleton-bar skel-right" style="width: 92px; height: 14px;"></span></td>
            <td><span class="skeleton-bar" style="width: 78px; height: 13px;"></span></td>
            <td class="sticky-actions-col">
              <div class="actions-group">
                <span class="skeleton-bar" style="width: 30px; height: 30px;"></span>
                <span class="skeleton-bar" style="width: 30px; height: 30px;"></span>
                <span class="skeleton-bar" style="width: 30px; height: 30px;"></span>
              </div>
            </td>
          </tr>
        </tbody>

        <tbody v-else-if="paginatedClients.length">
          <tr v-for="client in paginatedClients" :key="client.id">
            <td>
              <span class="client-name truncate block" :title="client.nom">{{ client.nom }}</span>
            </td>
            <td class="col-phone-cell">
              <span v-if="client.numero" class="font-mono text-xs text-secondary phone-nowrap">{{ client.numero }}</span>
              <span v-else class="text-muted text-xs">Non renseigné</span>
            </td>
            <td>
              <span
                class="badge prov-badge"
                :style="{
                  backgroundColor: getProvenanceStyle(client.provenance?.label || 'Direct').bg,
                  color: getProvenanceStyle(client.provenance?.label || 'Direct').text,
                  borderColor: getProvenanceStyle(client.provenance?.label || 'Direct').border
                }"
              >
                <span
                  class="badge-dot"
                  :style="{ backgroundColor: getProvenanceStyle(client.provenance?.label || 'Direct').dot }"
                ></span>
                <span>{{ client.provenance?.label || 'Direct' }}</span>
              </span>
            </td>
            <td class="text-right tabular-nums">
              <span class="font-semibold">{{ client.ventes_count || 0 }}</span>
            </td>
            <td class="text-right">
              <span class="money font-semibold text-emerald">{{ formatAriary(client.total_achats || 0) }}</span>
            </td>
            <td>
              <span class="text-secondary text-xs tabular-nums">{{ formatDate(client.created_at) }}</span>
            </td>
            <td class="sticky-actions-col text-right">
              <div class="actions-group">
                <button
                  type="button"
                  class="btn-icon"
                  title="Historique d'achats"
                  aria-label="Historique d'achats"
                  @click="viewHistory(client)"
                >
                  <History :size="14" />
                </button>
                <button
                  type="button"
                  class="btn-icon btn-edit-icon"
                  title="Modifier le client"
                  aria-label="Modifier le client"
                  @click="openEditModal(client)"
                >
                  <Pencil :size="14" />
                </button>
                <button
                  type="button"
                  class="btn-icon btn-danger-icon"
                  title="Supprimer le client"
                  aria-label="Supprimer le client"
                  @click="requestDeleteClient(client)"
                >
                  <Trash2 :size="14" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>

        <tbody v-else>
          <tr>
            <td colspan="7" class="empty-cell">
              <div class="empty-state-inner">
                <Users :size="36" class="text-muted" aria-hidden="true" />
                <p class="empty-title">Aucun client trouvé</p>
                <p class="text-xs text-muted">
                  {{ hasActiveFilters ? 'Essayez de modifier ou réinitialiser vos filtres.' : 'Ajoutez votre premier client pour commencer.' }}
                </p>
                <div class="empty-actions">
                  <button
                    v-if="hasActiveFilters"
                    type="button"
                    class="btn btn-secondary btn-sm"
                    @click="resetFilters"
                  >
                    <RotateCcw :size="13" />
                    <span>Réinitialiser</span>
                  </button>
                  <button type="button" class="btn btn-primary btn-sm" @click="openCreateModal">
                    <Plus :size="15" />
                    <span>Nouveau Client</span>
                  </button>
                </div>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Pagination -->
    <PaginationBar
      v-if="!loading && sortedClients.length > 0"
      :total="sortedClients.length"
      v-model:page="page"
      v-model:page-size="pageSize"
    />

    <!-- MODAL: Créer ou Modifier un Client -->
    <BaseModal
      v-model="showModal"
      :title="isEditing ? 'Modifier le client' : 'Nouveau client'"
      :subtitle="isEditing ? 'Mettez à jour les coordonnées et le canal d\'acquisition.' : 'Ajoutez un nouveau client à votre répertoire.'"
      size="sm"
      :persistent="submitting"
      @close="resetModalState"
    >
      <form id="client-form" @submit.prevent="submitClientForm" class="client-form">
        <div v-if="modalError" class="modal-error-alert" role="alert">
          <AlertCircle :size="15" class="flex-shrink-0" />
          <span>{{ modalError }}</span>
        </div>

        <div class="form-group">
          <label for="client-nom" class="form-label">Nom complet / Entreprise *</label>
          <input
            id="client-nom"
            name="nom"
            v-model="form.nom"
            required
            type="text"
            class="form-input"
            placeholder="Ex: Jean Dupont"
          />
        </div>

        <div class="form-group">
          <label for="client-numero" class="form-label">Numéro de téléphone / WhatsApp</label>
          <input
            id="client-numero"
            name="numero"
            v-model="form.numero"
            type="text"
            class="form-input"
            placeholder="Ex: 034 12 345 67"
          />
        </div>

        <div class="form-group" style="margin-bottom: 0;">
          <div class="label-row">
            <label v-if="showInlineProv" for="client-new-prov" class="form-label">
              Provenance (canal d'acquisition)
            </label>
            <span v-else class="form-label">
              Provenance (canal d'acquisition)
            </span>
            <button
              v-if="!showInlineProv"
              type="button"
              class="btn-link text-xs text-primary"
              @click="showInlineProv = true"
            >
              + Nouveau canal
            </button>
          </div>

          <div v-if="showInlineProv" class="inline-prov-row">
            <input
              id="client-new-prov"
              name="new_provenance"
              v-model="newProvInput"
              type="text"
              class="form-input inline-prov-input"
              placeholder="Ex: TikTok, Instagram..."
              @keyup.enter.prevent="quickCreateProvenance"
            />
            <button
              type="button"
              class="btn btn-primary btn-sm"
              :disabled="!newProvInput.trim() || creatingProv"
              @click="quickCreateProvenance"
            >
              <span>{{ creatingProv ? 'Ajout...' : 'Ajouter' }}</span>
            </button>
            <button
              type="button"
              class="btn-icon"
              aria-label="Annuler l'ajout de canal"
              title="Annuler"
              @click="showInlineProv = false; newProvInput = ''"
            >
              <X :size="14" />
            </button>
          </div>

          <SearchableSelect
            v-else
            id="client-prov-trigger"
            v-model="form.provenance_id"
            :options="provenances"
            label-key="label"
            value-key="id"
            placeholder="Choisir un canal / provenance"
            search-placeholder="Rechercher un canal..."
            allow-clear
          />
        </div>
      </form>

      <template #footer>
        <button type="button" class="btn btn-secondary btn-sm" :disabled="submitting" @click="closeModal">
          Annuler
        </button>
        <button type="submit" form="client-form" class="btn btn-primary btn-sm" :disabled="submitting">
          <span v-if="submitting">{{ isEditing ? 'Mise à jour...' : 'Enregistrement...' }}</span>
          <span v-else>{{ isEditing ? 'Mettre à jour' : 'Enregistrer' }}</span>
        </button>
      </template>
    </BaseModal>

    <!-- MODAL: Historique d'achats du Client -->
    <BaseModal
      v-model="showHistoryModal"
      :title="selectedClientHistory ? 'Historique — ' + selectedClientHistory.client_nom : 'Historique client'"
      subtitle="Détail des transactions passées"
      size="md"
    >
      <div v-if="selectedClientHistory?.historique_achats?.length" class="history-list">
        <div
          v-for="vente in selectedClientHistory.historique_achats"
          :key="vente.id"
          class="history-card"
        >
          <div class="history-card-header">
            <div class="history-meta">
              <span class="font-semibold text-sm">Vente #{{ vente.id }}</span>
              <span class="text-xs text-muted tabular-nums">{{ formatDate(vente.date) }}</span>
            </div>
            <div class="history-totals">
              <span class="badge badge-primary">{{ vente.methode_paiement }}</span>
              <span class="money font-semibold text-emerald">{{ formatAriary(vente.total) }}</span>
            </div>
          </div>

          <div class="order-items-table">
            <div
              v-for="(cmd, i) in vente.commandes"
              :key="i"
              class="order-item-row"
            >
              <span class="item-name">{{ cmd.quantite }}x {{ cmd.produit_nom }}</span>
              <span class="money item-price">{{ formatAriary(cmd.sous_total) }}</span>
            </div>
          </div>
        </div>
      </div>
      <div v-else class="history-empty">
        <History :size="28" class="text-muted" aria-hidden="true" />
        <p class="text-sm text-muted">Ce client n'a pas encore passé de commande.</p>
      </div>

      <template #footer>
        <button type="button" class="btn btn-secondary btn-sm" @click="showHistoryModal = false">
          Fermer
        </button>
      </template>
    </BaseModal>

    <!-- Confirm Delete Dialog -->
    <ConfirmDialog
      v-model="showDeleteConfirm"
      title="Supprimer ce client ?"
      :message="pendingDeleteClient ? `Voulez-vous supprimer définitivement « ${pendingDeleteClient.nom} » ? Cette action est irréversible.` : ''"
      confirm-text="Supprimer"
      cancel-text="Annuler"
      variant="danger"
      :loading="deleting"
      @confirm="confirmDeleteClient"
      @cancel="pendingDeleteClient = null"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  Search,
  Plus,
  History,
  Pencil,
  Trash2,
  X,
  Share2,
  Globe,
  SlidersHorizontal,
  RotateCcw,
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  AlertCircle,
  Users
} from '@lucide/vue'
import apiClient from '../api/client'
import BaseModal from '../components/BaseModal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import PaginationBar from '../components/PaginationBar.vue'
import MultiSelectDropdown from '../components/MultiSelectDropdown.vue'
import SearchableSelect from '../components/SearchableSelect.vue'
import { useToast } from '../composables/useToast'
import { formatAriary } from '../utils/formatters'
import { getProvenanceStyle } from '../utils/provenanceHelper'

const toast = useToast()

const clients = ref([])
const provenances = ref([])
const loading = ref(false)
const searchQuery = ref('')
const selectedProvenances = ref([])

// Pagination
const page = ref(1)
const pageSize = ref(25)

// Sort
const currentSort = ref({
  field: 'nom',
  direction: 'asc'
})
const sortSelectValue = ref('nom-asc')

let searchTimeout = null

// Create / Edit Modal
const showModal = ref(false)
const isEditing = ref(false)
const editingClientId = ref(null)
const modalError = ref('')
const submitting = ref(false)

const showInlineProv = ref(false)
const newProvInput = ref('')
const creatingProv = ref(false)

const form = ref({
  nom: '',
  numero: '',
  provenance_id: null
})

// History Modal
const showHistoryModal = ref(false)
const selectedClientHistory = ref(null)

// Delete Confirm
const showDeleteConfirm = ref(false)
const pendingDeleteClient = ref(null)
const deleting = ref(false)

const hasActiveFilters = computed(() => {
  return !!(selectedProvenances.value.length > 0 || searchQuery.value.trim())
})

const provenanceOptions = computed(() => {
  return provenances.value.map((p) => {
    const st = getProvenanceStyle(p.label)
    return {
      id: p.id,
      label: p.label,
      count: p.annotated_clients_count ?? p.clients_count,
      color: {
        dot: st.dot,
        text: st.text,
        bg: st.bg
      }
    }
  })
})

const sortedClients = computed(() => {
  if (!Array.isArray(clients.value)) return []
  const list = [...clients.value]
  const { field, direction } = currentSort.value
  const factor = direction === 'asc' ? 1 : -1

  return list.sort((a, b) => {
    switch (field) {
      case 'nom':
        return (a.nom || '').localeCompare(b.nom || '') * factor
      case 'provenance': {
        const provA = a.provenance?.label || 'Direct'
        const provB = b.provenance?.label || 'Direct'
        return provA.localeCompare(provB) * factor
      }
      case 'ventes':
        return ((Number(a.ventes_count) || 0) - (Number(b.ventes_count) || 0)) * factor
      case 'total':
        return ((Number(a.total_achats) || 0) - (Number(b.total_achats) || 0)) * factor
      case 'created_at':
        return ((new Date(a.created_at).getTime() || 0) - (new Date(b.created_at).getTime() || 0)) * factor
      default:
        return 0
    }
  })
})

const paginatedClients = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return sortedClients.value.slice(start, start + pageSize.value)
})

function onSearchInput() {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    page.value = 1
    fetchClients()
  }, 300)
}

function clearSearch() {
  searchQuery.value = ''
  page.value = 1
  fetchClients()
}

function onProvenancesChange() {
  page.value = 1
  fetchClients()
}

function toggleSort(field) {
  if (currentSort.value.field === field) {
    currentSort.value.direction = currentSort.value.direction === 'asc' ? 'desc' : 'asc'
  } else {
    currentSort.value.field = field
    currentSort.value.direction = (field === 'total' || field === 'ventes' || field === 'created_at') ? 'desc' : 'asc'
  }
  sortSelectValue.value = `${currentSort.value.field}-${currentSort.value.direction}`
  page.value = 1
  fetchClients()
}

function onSortSelectChange() {
  const [field, direction] = sortSelectValue.value.split('-')
  currentSort.value = { field, direction }
  page.value = 1
  fetchClients()
}

function removeProvenanceFilter(id) {
  const idx = selectedProvenances.value.indexOf(id)
  if (idx >= 0) {
    selectedProvenances.value.splice(idx, 1)
    page.value = 1
    fetchClients()
  }
}

function getProvenanceLabel(id) {
  const p = provenances.value.find((item) => String(item.id) === String(id))
  return p ? p.label : ''
}

function resetFilters() {
  selectedProvenances.value = []
  searchQuery.value = ''
  currentSort.value = { field: 'nom', direction: 'asc' }
  sortSelectValue.value = 'nom-asc'
  page.value = 1
  fetchClients()
}

async function quickCreateProvenance() {
  const label = newProvInput.value.trim()
  if (!label) return
  creatingProv.value = true
  try {
    const res = await apiClient.post('/clients/provenances/', { label })
    await fetchProvenances()
    form.value.provenance_id = res.data.id
    newProvInput.value = ''
    showInlineProv.value = false
    toast.success(`Canal « ${label} » ajouté.`)
  } catch (err) {
    toast.error(
      err.response?.data?.label?.[0] ||
      err.response?.data?.error ||
      'Erreur lors de la création de la provenance.'
    )
  } finally {
    creatingProv.value = false
  }
}

async function fetchClients() {
  loading.value = true
  try {
    const params = {}
    if (searchQuery.value.trim()) params.search = searchQuery.value.trim()
    if (selectedProvenances.value.length) {
      params.provenances = selectedProvenances.value.join(',')
    }

    const backendMap = {
      nom: 'nom',
      created_at: 'created_at',
      provenance: 'provenance__label'
    }
    const fieldName = backendMap[currentSort.value.field]
    if (fieldName) {
      params.ordering = currentSort.value.direction === 'desc' ? `-${fieldName}` : fieldName
    }

    const res = await apiClient.get('/clients/', { params })
    clients.value = res.data.results ?? res.data ?? []
  } catch (err) {
    console.error('Erreur chargement clients:', err)
    toast.error('Impossible de charger la liste des clients.')
  } finally {
    loading.value = false
  }
}

async function fetchProvenances() {
  try {
    const res = await apiClient.get('/clients/provenances/')
    provenances.value = res.data.results ?? res.data ?? []
  } catch (err) {
    console.error('Erreur provenances:', err)
  }
}

function openCreateModal() {
  isEditing.value = false
  editingClientId.value = null
  modalError.value = ''
  showInlineProv.value = false
  newProvInput.value = ''
  form.value = { nom: '', numero: '', provenance_id: null }
  showModal.value = true
}

function openEditModal(client) {
  isEditing.value = true
  editingClientId.value = client.id
  modalError.value = ''
  showInlineProv.value = false
  newProvInput.value = ''
  form.value = {
    nom: client.nom || '',
    numero: client.numero || '',
    provenance_id: client.provenance ? client.provenance.id : null
  }
  showModal.value = true
}

function resetModalState() {
  modalError.value = ''
  showInlineProv.value = false
  newProvInput.value = ''
}

function closeModal() {
  showModal.value = false
  resetModalState()
}

async function submitClientForm() {
  if (!form.value.nom?.trim()) {
    modalError.value = 'Veuillez renseigner un nom complet pour le client.'
    return
  }
  submitting.value = true
  modalError.value = ''
  try {
    const payload = {
      nom: form.value.nom.trim(),
      numero: form.value.numero ? form.value.numero.trim() : null,
      provenance_id: form.value.provenance_id || null
    }

    if (isEditing.value) {
      await apiClient.put(`/clients/${editingClientId.value}/`, payload)
      toast.success(`Client « ${payload.nom} » mis à jour.`)
    } else {
      await apiClient.post('/clients/', payload)
      toast.success(`Client « ${payload.nom} » créé.`)
    }
    closeModal()
    await fetchClients()
  } catch (err) {
    modalError.value =
      err.response?.data?.nom?.[0] ||
      err.response?.data?.numero?.[0] ||
      err.response?.data?.detail ||
      err.response?.data?.error ||
      "Une erreur est survenue lors de l'enregistrement du client."
  } finally {
    submitting.value = false
  }
}

async function viewHistory(client) {
  try {
    const res = await apiClient.get(`/clients/${client.id}/historique/`)
    selectedClientHistory.value = res.data
    showHistoryModal.value = true
  } catch (err) {
    toast.error("Impossible de charger l'historique du client.")
  }
}

function requestDeleteClient(client) {
  pendingDeleteClient.value = client
  showDeleteConfirm.value = true
}

async function confirmDeleteClient() {
  if (!pendingDeleteClient.value) return
  const target = pendingDeleteClient.value
  deleting.value = true
  try {
    await apiClient.delete(`/clients/${target.id}/`)
    showDeleteConfirm.value = false
    pendingDeleteClient.value = null
    toast.success(`Client « ${target.nom} » supprimé.`)
    await fetchClients()
    const maxPage = Math.max(1, Math.ceil(sortedClients.value.length / pageSize.value))
    if (page.value > maxPage) page.value = maxPage
  } catch (err) {
    toast.error('Impossible de supprimer ce client car il est rattaché à des ventes existantes.')
  } finally {
    deleting.value = false
  }
}

function formatDate(dateStr) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric'
  })
}

onMounted(() => {
  fetchClients()
  fetchProvenances()
})
</script>

<style scoped>
.clients-view {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

/* Compact Toolbar */
.toolbar-card {
  padding: 0.75rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.toolbar-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.search-box {
  position: relative;
  flex: 1;
  min-width: 220px;
  max-width: 340px;
}

.search-icon {
  position: absolute;
  left: 0.7rem;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-muted);
  pointer-events: none;
}

.search-input {
  width: 100%;
  height: 32px;
  min-height: 32px;
  padding: 0 2rem 0 2.15rem;
  font-size: 0.82rem;
}

.btn-clear-search {
  position: absolute;
  right: 0.5rem;
  top: 50%;
  transform: translateY(-50%);
  background: transparent;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.15rem;
  border-radius: var(--radius-xs);
}

.btn-clear-search:hover {
  color: var(--text-main);
  background: var(--bg-surface-3);
}

.sort-control {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  height: 32px;
  padding: 0 0.55rem 0 0.65rem;
  background: var(--bg-input);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
}

.sort-label {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.76rem;
  font-weight: 600;
  color: var(--text-muted);
  white-space: nowrap;
}

.sort-select {
  height: 28px;
  min-height: 28px;
  padding: 0 0.25rem;
  font-size: 0.78rem;
  font-weight: 600;
  background: transparent;
  border: none;
  color: var(--text-main);
  cursor: pointer;
  box-shadow: none;
}

.sort-select:focus {
  box-shadow: none;
}

.toolbar-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-left: auto;
}

/* Active Filters */
.active-filters-bar {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding-top: 0.6rem;
  border-top: 1px solid var(--border-subtle);
  flex-wrap: wrap;
}

.active-pills-wrap {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.active-filter-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  padding: 0.15rem 0.5rem;
  border-radius: var(--radius-full);
  font-size: 0.72rem;
  font-weight: 500;
  color: var(--text-secondary);
}

.active-filter-pill strong {
  color: var(--text-main);
}

.pill-dot {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-full);
  flex-shrink: 0;
}

.pill-remove-btn {
  background: transparent;
  border: none;
  color: inherit;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 1px;
  border-radius: var(--radius-full);
  opacity: 0.75;
}

.pill-remove-btn:hover {
  opacity: 1;
  background: var(--rose-soft);
  color: var(--rose-text);
}

/* Zero-Clip 7-Column Table */
.clients-table {
  min-width: 760px;
}

.col-client { min-width: 170px; max-width: 240px; }
.col-phone { width: 160px; white-space: nowrap; }
.col-phone-cell,
.phone-nowrap {
  white-space: nowrap;
}
.col-prov { width: 140px; }
.col-ventes { width: 80px; }
.col-total { width: 135px; }
.col-date { width: 112px; }
.col-actions { width: 110px; }

.sticky-actions-col {
  position: sticky;
  right: 0;
  width: 110px;
  min-width: 110px;
  background: var(--bg-surface-1);
  border-left: 1px solid var(--border-subtle);
  z-index: 2;
}

.data-table thead .sticky-actions-col {
  background: var(--bg-inset);
  z-index: 3;
}

.data-table tbody tr:hover .sticky-actions-col {
  background: var(--bg-surface-2);
}

.sortable-th {
  cursor: pointer;
  user-select: none;
  transition: color var(--transition-fast), background-color var(--transition-fast);
}

.sortable-th:hover {
  color: var(--text-main);
  background: var(--bg-surface-2);
}

.th-content {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.justify-end {
  justify-content: flex-end;
}

.sort-active {
  color: var(--primary-hover);
}

.sort-idle {
  color: var(--text-muted);
  opacity: 0.45;
}

.sortable-th:hover .sort-idle {
  opacity: 0.85;
}

.client-name {
  font-weight: 600;
  font-size: 0.86rem;
  color: var(--text-main);
}

.prov-badge {
  border-width: 1px;
  border-style: solid;
  font-weight: 600;
}

.badge-dot {
  width: 5px;
  height: 5px;
  border-radius: var(--radius-full);
  flex-shrink: 0;
}

.actions-group {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.25rem;
}

.btn-edit-icon:hover:not(:disabled) {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.btn-danger-icon:hover:not(:disabled) {
  background: var(--rose-soft);
  border-color: var(--rose-border);
  color: var(--rose-text);
}

.skel-right {
  margin-left: auto;
}

/* Empty State */
.empty-cell {
  padding: 3rem 1rem !important;
}

.empty-state-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  text-align: center;
}

.empty-title {
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--text-main);
  margin-top: 0.25rem;
}

.empty-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-top: 0.5rem;
}

/* Modal Form */
.client-form {
  display: flex;
  flex-direction: column;
}

.modal-error-alert {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.65rem 0.85rem;
  border-radius: var(--radius-sm);
  background: var(--rose-soft);
  border: 1px solid var(--rose-border);
  color: var(--rose-text);
  font-size: 0.82rem;
  margin-bottom: 1rem;
}

.label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.btn-link {
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
  font-weight: 600;
}

.btn-link:hover {
  text-decoration: underline;
}

.inline-prov-row {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.inline-prov-input {
  flex: 1;
  min-width: 0;
  min-height: 32px;
  height: 32px;
  font-size: 0.82rem;
}

/* History Modal */
.history-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.history-card {
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 0.85rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.history-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  border-bottom: 1px solid var(--border-subtle);
  padding-bottom: 0.5rem;
}

.history-meta {
  display: flex;
  align-items: baseline;
  gap: 0.6rem;
}

.history-totals {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.order-items-table {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.order-item-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.82rem;
}

.item-name {
  color: var(--text-secondary);
}

.item-price {
  font-weight: 600;
  color: var(--emerald-text);
}

.history-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  padding: 2.25rem 1rem;
  text-align: center;
}
</style>
