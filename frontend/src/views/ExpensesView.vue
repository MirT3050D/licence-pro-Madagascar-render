<template>
  <div class="expenses-view">
    <!-- Header with Breadcrumb, Title & Actions -->
    <div class="view-header">
      <div class="header-info">
        <div class="title-with-badge">
          <h2>Gestion des Dépenses</h2>
          <span class="badge badge-rose">{{ expenses.length }} dépenses</span>
        </div>
        <p class="text-sm text-muted">
          Suivi des charges d'exploitation, abonnements, salaires, loyers et investissements.
        </p>
      </div>

      <div class="header-actions">
        <button @click="fetchExpenses" class="btn btn-secondary" :disabled="loading" title="Actualiser la liste">
          <RefreshCw :size="16" :class="{ 'spin-icon': loading }" />
          <span>Actualiser</span>
        </button>
        <button @click="openCreateModal" class="btn btn-primary btn-new-expense">
          <Plus :size="18" />
          <span>Nouvelle Dépense</span>
        </button>
      </div>
    </div>

    <!-- Feedback Banner / Action Message -->
    <div v-if="actionMessage" class="action-alert animate-fade" :class="actionType">
      <CheckCircle2 v-if="actionType === 'success'" :size="18" class="text-emerald flex-shrink-0" />
      <AlertCircle v-else :size="18" class="text-rose flex-shrink-0" />
      <span>{{ actionMessage }}</span>
      <button @click="actionMessage = ''" class="btn-clear-alert"><X :size="14" /></button>
    </div>

    <!-- KPI Cards Summary -->
    <div class="kpi-grid">
      <!-- Total Dépenses -->
      <div class="card kpi-card kpi-card-expense">
        <div class="kpi-icon-box rose">
          <Receipt :size="22" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">TOTAL DÉPENSES</span>
          <span class="kpi-value text-rose">{{ formatCurrency(statsData.total || 0) }}</span>
          <span class="kpi-subtext">Sur la sélection active</span>
        </div>
      </div>

      <!-- Nombre d'opérations -->
      <div class="card kpi-card">
        <div class="kpi-icon-box cyan">
          <Layers :size="22" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">NOMBRE D'OPÉRATIONS</span>
          <span class="kpi-value">{{ statsData.count || 0 }}</span>
          <span class="kpi-subtext">Dépenses enregistrées</span>
        </div>
      </div>

      <!-- Dépense Moyenne -->
      <div class="card kpi-card">
        <div class="kpi-icon-box amber">
          <CreditCard :size="22" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">DÉPENSE MOYENNE</span>
          <span class="kpi-value text-amber">{{ formatCurrency(statsData.moyenne || 0) }}</span>
          <span class="kpi-subtext">Coût moyen par poste</span>
        </div>
      </div>

      <!-- Principal Poste de Dépense -->
      <div class="card kpi-card">
        <div class="kpi-icon-box emerald">
          <TrendingDown :size="22" />
        </div>
        <div class="kpi-body">
          <span class="kpi-label">POSTE PRINCIPAL</span>
          <span class="kpi-value text-emerald font-truncate" :title="topCategoryLabel">
            {{ topCategoryLabel }}
          </span>
          <span class="kpi-subtext" v-if="statsData.par_categorie?.length">
            {{ statsData.par_categorie[0]?.pourcentage }}% des dépenses
          </span>
          <span class="kpi-subtext" v-else>Aucune dépense</span>
        </div>
      </div>
    </div>

    <!-- Toolbar: Search, Category & Date Filters -->
    <div class="card toolbar-card">
      <div class="toolbar-top">
        <!-- Search Box -->
        <div class="search-box">
          <Search :size="18" class="search-icon" />
          <input
            v-model="searchQuery"
            type="text"
            class="form-input search-input"
            placeholder="Rechercher par libellé, note, bénéficiaire ou justificatif..."
            @input="debounceFetch"
          />
          <button v-if="searchQuery" @click="clearSearch" class="btn-clear-search">
            <X :size="14" />
          </button>
        </div>

        <!-- Category Dropdown Filter -->
        <div class="filter-group">
          <label class="filter-label">Catégorie :</label>
          <select v-model="selectedCategory" @change="fetchExpenses" class="form-input form-select category-select">
            <option value="">Toutes les catégories</option>
            <option v-for="cat in categoriesList" :key="cat.value" :value="cat.value">
              {{ cat.label }}
            </option>
          </select>
        </div>

        <!-- Period Presets -->
        <div class="period-pills">
          <button
            type="button"
            class="period-pill"
            :class="{ active: activePeriodPreset === 'all' }"
            @click="setPeriodPreset('all')"
          >
            Tous
          </button>
          <button
            type="button"
            class="period-pill"
            :class="{ active: activePeriodPreset === 'today' }"
            @click="setPeriodPreset('today')"
          >
            Aujourd'hui
          </button>
          <button
            type="button"
            class="period-pill"
            :class="{ active: activePeriodPreset === 'month' }"
            @click="setPeriodPreset('month')"
          >
            Ce mois
          </button>
          <button
            type="button"
            class="period-pill"
            :class="{ active: activePeriodPreset === 'last30' }"
            @click="setPeriodPreset('last30')"
          >
            30 derniers jours
          </button>
        </div>
      </div>

      <!-- Custom Date Range Row -->
      <div class="toolbar-custom-date">
        <div class="date-range-fields">
          <div class="date-field">
            <span class="date-field-label">Du :</span>
            <input
              type="date"
              v-model="dateDebut"
              @change="onCustomDateChange"
              class="form-input date-input"
            />
          </div>
          <div class="date-field">
            <span class="date-field-label">Au :</span>
            <input
              type="date"
              v-model="dateFin"
              @change="onCustomDateChange"
              class="form-input date-input"
            />
          </div>
          <button
            v-if="dateDebut || dateFin"
            @click="resetDateFilter"
            class="btn-reset-date"
            title="Réinitialiser les dates"
          >
            <X :size="14" /> Effacer dates
          </button>
        </div>

        <!-- Active Filter Indicator -->
        <div class="filter-summary text-xs text-muted">
          <span>Affichage de <strong>{{ expenses.length }}</strong> dépense(s)</span>
          <span v-if="statsData.total" class="font-mono text-rose ml-2 font-bold">
            Total : {{ formatCurrency(statsData.total) }}
          </span>
        </div>
      </div>
    </div>

    <!-- Loading State -->
    <div v-if="loading" class="loading-state card">
      <RefreshCw :size="32" class="spin-icon text-primary" />
      <span>Chargement des dépenses...</span>
    </div>

    <!-- Empty State -->
    <div v-else-if="expenses.length === 0" class="empty-state card">
      <div class="empty-icon-wrap rose">
        <Receipt :size="48" class="text-rose" />
      </div>
      <h3>Aucune dépense trouvée</h3>
      <p class="text-muted text-sm">
        {{
          searchQuery || selectedCategory || dateDebut || dateFin
            ? "Aucune dépense ne correspond à vos filtres actuels."
            : "Vous n'avez pas encore enregistré de dépenses. Ajoutez votre première charge pour suivre votre bilan net."
        }}
      </p>
      <div class="empty-actions">
        <button
          v-if="searchQuery || selectedCategory || dateDebut || dateFin"
          @click="resetAllFilters"
          class="btn btn-secondary mt-3 mr-2"
        >
          <X :size="16" />
          <span>Réinitialiser les filtres</span>
        </button>
        <button @click="openCreateModal" class="btn btn-primary mt-3">
          <Plus :size="16" />
          <span>Ajouter une dépense</span>
        </button>
      </div>
    </div>

    <!-- Expenses Table View -->
    <div v-else class="card table-card p-0">
      <div class="table-responsive">
        <table class="expenses-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Dépense & Notes</th>
              <th>Catégorie</th>
              <th>Bénéficiaire</th>
              <th>Justificatif</th>
              <th class="text-right">Montant</th>
              <th>Auteur</th>
              <th class="text-center">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in expenses" :key="item.id" class="expense-row">
              <!-- Date -->
              <td class="col-date">
                <div class="date-badge">
                  <Calendar :size="13" class="text-muted" />
                  <span>{{ formatDate(item.date) }}</span>
                </div>
              </td>

              <!-- Titre & Notes -->
              <td class="col-title">
                <div class="title-cell">
                  <div class="expense-title">{{ item.titre }}</div>
                  <div v-if="item.description" class="expense-desc text-muted text-xs">
                    {{ item.description }}
                  </div>
                </div>
              </td>

              <!-- Catégorie -->
              <td class="col-cat">
                <span class="cat-pill" :class="'cat-' + item.categorie">
                  <component :is="getCategoryIcon(item.categorie)" :size="12" />
                  <span>{{ item.categorie_display || getCategoryLabel(item.categorie) }}</span>
                </span>
              </td>

              <!-- Bénéficiaire -->
              <td class="col-beneficiaire">
                <span v-if="item.beneficiaire" class="beneficiaire-text">
                  {{ item.beneficiaire }}
                </span>
                <span v-else class="text-muted text-xs">—</span>
              </td>

              <!-- Justificatif / Pièce jointe -->
              <td class="col-justificatif">
                <a
                  v-if="isLink(item.justificatif)"
                  :href="item.justificatif"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="justif-link"
                  title="Ouvrir le justificatif ou la facture"
                >
                  <ExternalLink :size="13" />
                  <span>Voir pièce</span>
                </a>
                <span
                  v-else-if="item.justificatif"
                  class="justif-ref text-xs text-muted"
                  :title="item.justificatif"
                >
                  <FileText :size="13" />
                  <span>{{ truncateText(item.justificatif, 18) }}</span>
                </span>
                <span v-else class="text-muted text-xs">—</span>
              </td>

              <!-- Montant -->
              <td class="col-amount text-right">
                <div class="amount-val text-rose font-mono">
                  - {{ formatCurrency(item.montant) }}
                </div>
              </td>

              <!-- Auteur -->
              <td class="col-author">
                <div class="author-badge text-xs text-muted">
                  <User :size="12" />
                  <span>{{ item.cree_par_nom || 'Admin' }}</span>
                </div>
              </td>

              <!-- Actions -->
              <td class="col-actions text-center">
                <div class="action-buttons">
                  <button
                    @click="openEditModal(item)"
                    class="btn-icon btn-edit-icon"
                    title="Modifier la dépense"
                  >
                    <Edit3 :size="15" />
                  </button>
                  <button
                    @click="confirmDelete(item)"
                    class="btn-icon btn-delete-icon"
                    title="Supprimer la dépense"
                  >
                    <Trash2 :size="15" />
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- MODAL: CRÉER / MODIFIER UNE DÉPENSE -->
    <div v-if="showModal" class="modal-backdrop" @click.self="closeModal">
      <div class="modal-container card animate-scale">
        <div class="modal-header">
          <div class="modal-title-wrap">
            <div class="modal-icon-box rose">
              <Receipt :size="20" />
            </div>
            <div>
              <h3>{{ isEditing ? 'Modifier la Dépense' : 'Enregistrer une Dépense' }}</h3>
              <p class="text-xs text-muted">
                {{ isEditing ? "Mettez à jour les informations de cette dépense." : "Ajoutez une nouvelle charge d'exploitation ou dépense opérationnelle." }}
              </p>
            </div>
          </div>
          <button @click="closeModal" class="btn-close-modal"><X :size="18" /></button>
        </div>

        <form @submit.prevent="submitExpense" class="modal-body">
          <!-- Error alert in modal -->
          <div v-if="modalError" class="modal-error-alert">
            <AlertCircle :size="16" class="flex-shrink-0" />
            <span>{{ modalError }}</span>
          </div>

          <!-- Titre / Libellé -->
          <div class="form-group">
            <label class="form-label required">Titre / Intitulé de la dépense</label>
            <input
              v-model="form.titre"
              type="text"
              class="form-input"
              placeholder="Ex: Facture Fibre Orange, Abonnement Canva Pro, Loyer bureau..."
              required
            />
          </div>

          <!-- Montant & Date -->
          <div class="form-row">
            <div class="form-group flex-1">
              <label class="form-label required">Montant (Ariary)</label>
              <div class="input-with-suffix">
                <input
                  v-model.number="form.montant"
                  type="number"
                  step="1"
                  min="0"
                  class="form-input text-right font-mono"
                  placeholder="0"
                  required
                />
                <span class="input-suffix">Ar</span>
              </div>
              <span v-if="form.montant" class="field-hint text-rose font-mono">
                {{ formatCurrency(form.montant) }}
              </span>
            </div>

            <div class="form-group flex-1">
              <label class="form-label required">Date de la dépense</label>
              <input
                v-model="form.date"
                type="date"
                class="form-input"
                required
              />
            </div>
          </div>

          <!-- Catégorie & Bénéficiaire -->
          <div class="form-row">
            <div class="form-group flex-1">
              <label class="form-label required">Catégorie</label>
              <select v-model="form.categorie" class="form-input form-select" required>
                <option v-for="cat in categoriesList" :key="cat.value" :value="cat.value">
                  {{ cat.label }}
                </option>
              </select>
            </div>

            <div class="form-group flex-1">
              <label class="form-label">Bénéficiaire / Prestataire</label>
              <input
                v-model="form.beneficiaire"
                type="text"
                class="form-input"
                placeholder="Ex: Orange Madagascar, Bailleur, Meta Ads..."
              />
            </div>
          </div>

          <!-- Justificatif / Facture -->
          <div class="form-group">
            <label class="form-label">Justificatif / Facture / Référence</label>
            <input
              v-model="form.justificatif"
              type="text"
              class="form-input"
              placeholder="Lien Google Drive, URL externe ou référence facture (FAC-2024-001)..."
            />
            <span class="field-hint text-xs text-muted">
              Collez un lien partagé Google Drive ou tapez le numéro de facture.
            </span>
          </div>

          <!-- Description / Notes -->
          <div class="form-group">
            <label class="form-label">Description & Détails complémentaires</label>
            <textarea
              v-model="form.description"
              class="form-input form-textarea"
              rows="3"
              placeholder="Précisions sur la dépense, période couverte, mode de règlement utilisé..."
            ></textarea>
          </div>

          <!-- Modal Actions -->
          <div class="modal-footer">
            <button type="button" @click="closeModal" class="btn btn-secondary">
              Annuler
            </button>
            <button type="submit" class="btn btn-primary" :disabled="saving">
              <RefreshCw v-if="saving" :size="16" class="spin-icon" />
              <span>{{ saving ? 'Enregistrement...' : (isEditing ? 'Mettre à jour' : 'Enregistrer la dépense') }}</span>
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: CONFIRMATION SUPPRESSION -->
    <div v-if="showDeleteModal" class="modal-backdrop" @click.self="showDeleteModal = false">
      <div class="modal-container delete-modal card animate-scale">
        <div class="delete-icon-box">
          <AlertTriangle :size="32" class="text-rose" />
        </div>
        <h3>Confirmer la suppression</h3>
        <p class="text-sm text-muted">
          Êtes-vous certain de vouloir supprimer définitivement cette dépense ?
        </p>

        <div v-if="expenseToDelete" class="delete-summary-card">
          <div class="delete-item-title">{{ expenseToDelete.titre }}</div>
          <div class="delete-item-meta">
            <span class="badge badge-rose">{{ formatCurrency(expenseToDelete.montant) }}</span>
            <span class="text-xs text-muted">{{ formatDate(expenseToDelete.date) }}</span>
          </div>
        </div>

        <div class="delete-modal-actions">
          <button @click="showDeleteModal = false" class="btn btn-secondary" :disabled="deleting">
            Annuler
          </button>
          <button @click="executeDelete" class="btn btn-danger" :disabled="deleting">
            <RefreshCw v-if="deleting" :size="16" class="spin-icon" />
            <span>{{ deleting ? 'Suppression...' : 'Supprimer définitivement' }}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  Receipt,
  Plus,
  RefreshCw,
  Search,
  X,
  Calendar,
  Layers,
  CreditCard,
  TrendingDown,
  CheckCircle2,
  AlertCircle,
  ExternalLink,
  FileText,
  User,
  Edit3,
  Trash2,
  AlertTriangle,
  Megaphone,
  Wrench,
  Users,
  Home,
  Truck,
  DollarSign,
  Laptop,
  Phone,
  HelpCircle,
} from 'lucide-vue-next'
import apiClient from '../api/client'
import { useAuth } from '../composables/useAuth'

const { isSuperAdmin } = useAuth()

// State
const expenses = ref([])
const loading = ref(false)
const saving = ref(false)
const deleting = ref(false)
const actionMessage = ref('')
const actionType = ref('success')

// Stats state
const statsData = ref({
  total: 0,
  count: 0,
  moyenne: 0,
  par_categorie: [],
})

// Categories definition
const categoriesList = ref([
  { value: 'marketing', label: 'Marketing & Publicité' },
  { value: 'outils', label: 'Outils & Logiciels / Licences' },
  { value: 'salaires', label: 'Salaires & Commissions' },
  { value: 'loyer', label: 'Loyer & Charges locatives' },
  { value: 'logistique', label: 'Logistique, Transport & Livraison' },
  { value: 'frais_bancaires', label: 'Frais bancaires & Transactions' },
  { value: 'materiel', label: 'Matériel & Équipements' },
  { value: 'communication', label: 'Téléphonie & Internet' },
  { value: 'autre', label: 'Autre dépense' },
])

// Filter state
const searchQuery = ref('')
const selectedCategory = ref('')
const activePeriodPreset = ref('all')
const dateDebut = ref('')
const dateFin = ref('')
let debounceTimer = null

// Modal state
const showModal = ref(false)
const isEditing = ref(false)
const editingId = ref(null)
const modalError = ref('')
const form = ref({
  titre: '',
  montant: '',
  date: new Date().toISOString().substring(0, 10),
  categorie: 'marketing',
  beneficiaire: '',
  description: '',
  justificatif: '',
})

// Delete modal state
const showDeleteModal = ref(false)
const expenseToDelete = ref(null)

// Computed
const topCategoryLabel = computed(() => {
  if (statsData.value?.par_categorie?.length) {
    return statsData.value.par_categorie[0].label || 'N/A'
  }
  return 'Aucun'
})

// Format helpers
function formatCurrency(val) {
  const num = Number(val)
  if (isNaN(num)) return '0 Ar'
  return new Intl.NumberFormat('fr-MG').format(Math.round(num)) + ' Ar'
}

function formatDate(dateStr) {
  if (!dateStr) return '—'
  const parts = dateStr.split('-')
  if (parts.length === 3) {
    return `${parts[2]}/${parts[1]}/${parts[0]}`
  }
  return dateStr
}

function truncateText(str, max = 20) {
  if (!str) return ''
  return str.length > max ? str.substring(0, max) + '...' : str
}

function isLink(str) {
  if (!str) return false
  const trimmed = str.trim()
  return trimmed.startsWith('http://') || trimmed.startsWith('https://')
}

function getCategoryLabel(val) {
  const found = categoriesList.value.find(c => c.value === val)
  return found ? found.label : val
}

function getCategoryIcon(cat) {
  switch (cat) {
    case 'marketing':
      return Megaphone
    case 'outils':
      return Wrench
    case 'salaires':
      return Users
    case 'loyer':
      return Home
    case 'logistique':
      return Truck
    case 'frais_bancaires':
      return DollarSign
    case 'materiel':
      return Laptop
    case 'communication':
      return Phone
    default:
      return HelpCircle
  }
}

// Fetching
async function fetchExpenses() {
  loading.value = true
  try {
    const params = {}
    if (searchQuery.value.trim()) params.search = searchQuery.value.trim()
    if (selectedCategory.value) params.categorie = selectedCategory.value
    if (dateDebut.value) params.date_debut = dateDebut.value
    if (dateFin.value) params.date_fin = dateFin.value

    const [resList, resStats] = await Promise.all([
      apiClient.get('/depenses/', { params }),
      apiClient.get('/depenses/stats/', { params }),
    ])

    expenses.value = Array.isArray(resList.data) ? resList.data : (resList.data.results || [])
    statsData.value = resStats.data || { total: 0, count: 0, moyenne: 0, par_categorie: [] }
  } catch (err) {
    console.error('Erreur chargement dépenses:', err)
    showFeedback("Erreur lors de la récupération des dépenses.", 'error')
  } finally {
    loading.value = false
  }
}

function debounceFetch() {
  clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => {
    fetchExpenses()
  }, 350)
}

function clearSearch() {
  searchQuery.value = ''
  fetchExpenses()
}

const pad = (n) => String(n).padStart(2, '0')
const formatLocalDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

// Period presets
function setPeriodPreset(preset) {
  activePeriodPreset.value = preset
  const today = new Date()

  if (preset === 'all') {
    dateDebut.value = ''
    dateFin.value = ''
  } else if (preset === 'today') {
    const dStr = formatLocalDate(today)
    dateDebut.value = dStr
    dateFin.value = dStr
  } else if (preset === 'month') {
    const year = today.getFullYear()
    const month = pad(today.getMonth() + 1)
    const firstDay = `${year}-${month}-01`
    const lastDayDate = new Date(year, today.getMonth() + 1, 0)
    const lastDay = formatLocalDate(lastDayDate)
    dateDebut.value = firstDay
    dateFin.value = lastDay
  } else if (preset === 'last30') {
    const dPast = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 30)
    dateDebut.value = formatLocalDate(dPast)
    dateFin.value = formatLocalDate(today)
  }

  fetchExpenses()
}

function onCustomDateChange() {
  activePeriodPreset.value = 'custom'
  fetchExpenses()
}

function resetDateFilter() {
  dateDebut.value = ''
  dateFin.value = ''
  activePeriodPreset.value = 'all'
  fetchExpenses()
}

function resetAllFilters() {
  searchQuery.value = ''
  selectedCategory.value = ''
  dateDebut.value = ''
  dateFin.value = ''
  activePeriodPreset.value = 'all'
  fetchExpenses()
}

// Create / Edit modal handling
function openCreateModal() {
  isEditing.value = false
  editingId.value = null
  modalError.value = ''
  form.value = {
    titre: '',
    montant: '',
    date: new Date().toISOString().substring(0, 10),
    categorie: 'marketing',
    beneficiaire: '',
    description: '',
    justificatif: '',
  }
  showModal.value = true
}

function openEditModal(item) {
  isEditing.value = true
  editingId.value = item.id
  modalError.value = ''
  form.value = {
    titre: item.titre,
    montant: item.montant,
    date: item.date,
    categorie: item.categorie || 'autre',
    beneficiaire: item.beneficiaire || '',
    description: item.description || '',
    justificatif: item.justificatif || '',
  }
  showModal.value = true
}

function closeModal() {
  showModal.value = false
  modalError.value = ''
}

async function submitExpense() {
  modalError.value = ''
  if (!form.value.titre.trim()) {
    modalError.value = "Veuillez renseigner un titre ou intitulé pour la dépense."
    return
  }
  if (!form.value.montant || Number(form.value.montant) <= 0) {
    modalError.value = "Veuillez renseigner un montant valide supérieur à 0 Ar."
    return
  }

  saving.value = true
  try {
    const payload = {
      titre: form.value.titre.trim(),
      montant: Number(form.value.montant),
      date: form.value.date,
      categorie: form.value.categorie,
      beneficiaire: form.value.beneficiaire.trim() || null,
      description: form.value.description.trim() || null,
      justificatif: form.value.justificatif.trim() || null,
    }

    if (isEditing.value) {
      await apiClient.put(`/depenses/${editingId.value}/`, payload)
      showFeedback("Dépense mise à jour avec succès !", 'success')
    } else {
      await apiClient.post('/depenses/', payload)
      showFeedback("Nouvelle dépense enregistrée avec succès !", 'success')
    }

    closeModal()
    fetchExpenses()
  } catch (err) {
    console.error('Erreur enregistrement dépense:', err)
    modalError.value =
      err.response?.data?.detail ||
      err.response?.data?.error ||
      "Une erreur est survenue lors de l'enregistrement de la dépense."
  } finally {
    saving.value = false
  }
}

// Delete handling
function confirmDelete(item) {
  expenseToDelete.value = item
  showDeleteModal.value = true
}

async function executeDelete() {
  if (!expenseToDelete.value) return
  deleting.value = true
  try {
    await apiClient.delete(`/depenses/${expenseToDelete.value.id}/`)
    showFeedback(`La dépense « ${expenseToDelete.value.titre} » a été supprimée.`, 'success')
    showDeleteModal.value = false
    expenseToDelete.value = null
    fetchExpenses()
  } catch (err) {
    console.error('Erreur suppression dépense:', err)
    showFeedback("Erreur lors de la suppression de la dépense.", 'error')
  } finally {
    deleting.value = false
  }
}

function showFeedback(msg, type = 'success') {
  actionMessage.value = msg
  actionType.value = type
  setTimeout(() => {
    if (actionMessage.value === msg) {
      actionMessage.value = ''
    }
  }, 4500)
}

onMounted(() => {
  fetchExpenses()
})
</script>

<style scoped>
.expenses-view {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

/* Header */
.view-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
}

.header-info {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.title-with-badge {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.title-with-badge h2 {
  font-size: 1.75rem;
  font-weight: 800;
  letter-spacing: -0.03em;
  background: linear-gradient(135deg, #fff 0%, #cbd5e1 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.btn-new-expense {
  background: linear-gradient(135deg, #f43f5e 0%, #e11d48 100%);
  border-color: rgba(244, 63, 94, 0.4);
  box-shadow: 0 4px 18px rgba(244, 63, 94, 0.35);
}

.btn-new-expense:hover {
  background: linear-gradient(135deg, #fb7185 0%, #f43f5e 100%);
  box-shadow: 0 6px 22px rgba(244, 63, 94, 0.5);
  transform: translateY(-1px);
}

/* Alert Notification */
.action-alert {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.85rem 1.25rem;
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  font-weight: 500;
}

.action-alert.success {
  background: rgba(16, 185, 129, 0.12);
  border: 1px solid rgba(16, 185, 129, 0.35);
  color: #34d399;
}

.action-alert.error {
  background: rgba(244, 63, 94, 0.12);
  border: 1px solid rgba(244, 63, 94, 0.35);
  color: #fb7185;
}

.btn-clear-alert {
  background: none;
  border: none;
  color: inherit;
  margin-left: auto;
  cursor: pointer;
  opacity: 0.7;
}

.btn-clear-alert:hover {
  opacity: 1;
}

/* KPI Cards */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 1.25rem;
}

.kpi-card {
  display: flex;
  align-items: center;
  gap: 1.25rem;
  padding: 1.25rem 1.5rem;
  transition: transform var(--transition-fast), border-color var(--transition-fast);
}

.kpi-card:hover {
  transform: translateY(-2px);
}

.kpi-card-expense {
  border-color: rgba(244, 63, 94, 0.3);
  box-shadow: 0 8px 24px rgba(244, 63, 94, 0.08);
}

.kpi-icon-box {
  width: 50px;
  height: 50px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.kpi-icon-box.rose {
  background: rgba(244, 63, 94, 0.15);
  color: #f43f5e;
  border: 1px solid rgba(244, 63, 94, 0.3);
}

.kpi-icon-box.cyan {
  background: rgba(0, 210, 255, 0.15);
  color: #00d2ff;
  border: 1px solid rgba(0, 210, 255, 0.3);
}

.kpi-icon-box.amber {
  background: rgba(245, 158, 11, 0.15);
  color: #f59e0b;
  border: 1px solid rgba(245, 158, 11, 0.3);
}

.kpi-icon-box.emerald {
  background: rgba(16, 185, 129, 0.15);
  color: #10b981;
  border: 1px solid rgba(16, 185, 129, 0.3);
}

.kpi-body {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.kpi-label {
  font-size: 0.675rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}

.kpi-value {
  font-size: 1.5rem;
  font-weight: 800;
  line-height: 1.2;
  margin: 0.2rem 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.kpi-subtext {
  font-size: 0.725rem;
  color: var(--text-muted);
}

/* Toolbar */
.toolbar-card {
  padding: 1.25rem 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.toolbar-top {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem;
}

.search-box {
  flex: 1;
  min-width: 260px;
  position: relative;
  display: flex;
  align-items: center;
}

.search-icon {
  position: absolute;
  left: 0.85rem;
  color: var(--text-muted);
  pointer-events: none;
}

.search-input {
  width: 100%;
  padding-left: 2.5rem;
  padding-right: 2.2rem;
  height: 42px;
}

.btn-clear-search {
  position: absolute;
  right: 0.75rem;
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.filter-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
  white-space: nowrap;
}

.category-select {
  height: 42px;
  min-width: 200px;
}

.period-pills {
  display: flex;
  background: rgba(0, 0, 0, 0.25);
  padding: 0.25rem;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  gap: 0.25rem;
}

.period-pill {
  background: none;
  border: none;
  color: var(--text-muted);
  padding: 0.35rem 0.75rem;
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.period-pill:hover {
  color: var(--text-main);
}

.period-pill.active {
  background: var(--primary-light);
  color: var(--primary);
  border: 1px solid rgba(0, 210, 255, 0.3);
}

.toolbar-custom-date {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border-subtle);
}

.date-range-fields {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.date-field {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.date-field-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text-muted);
}

.date-input {
  height: 36px;
  font-size: 0.8rem;
  padding: 0.25rem 0.6rem;
}

.btn-reset-date {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  background: none;
  border: 1px dashed var(--border-subtle);
  color: var(--text-muted);
  font-size: 0.75rem;
  padding: 0.35rem 0.75rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

.btn-reset-date:hover {
  color: var(--rose);
  border-color: var(--rose);
}

/* Table Card */
.table-card {
  overflow: hidden;
}

.table-responsive {
  width: 100%;
  overflow-x: auto;
}

.expenses-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.875rem;
  text-align: left;
}

.expenses-table th {
  background: rgba(10, 20, 36, 0.65);
  color: var(--text-muted);
  font-weight: 700;
  font-size: 0.725rem;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  padding: 0.9rem 1.25rem;
  border-bottom: 1px solid var(--border-subtle);
  white-space: nowrap;
}

.expenses-table td {
  padding: 1rem 1.25rem;
  border-bottom: 1px solid var(--border-subtle);
  vertical-align: middle;
}

.expense-row {
  transition: background var(--transition-fast);
}

.expense-row:hover {
  background: rgba(255, 255, 255, 0.025);
}

.date-badge {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.825rem;
  font-weight: 600;
  color: var(--text-secondary);
  white-space: nowrap;
}

.title-cell {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  max-width: 320px;
}

.expense-title {
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.3;
}

.expense-desc {
  line-height: 1.35;
}

/* Category Pill */
.cat-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.725rem;
  font-weight: 600;
  padding: 0.25rem 0.6rem;
  border-radius: 9999px;
  white-space: nowrap;
}

.cat-marketing {
  background: rgba(244, 63, 94, 0.14);
  color: #fb7185;
  border: 1px solid rgba(244, 63, 94, 0.3);
}

.cat-outils {
  background: rgba(0, 210, 255, 0.14);
  color: #38bdf8;
  border: 1px solid rgba(0, 210, 255, 0.3);
}

.cat-salaires {
  background: rgba(16, 185, 129, 0.14);
  color: #34d399;
  border: 1px solid rgba(16, 185, 129, 0.3);
}

.cat-loyer {
  background: rgba(168, 85, 247, 0.14);
  color: #c084fc;
  border: 1px solid rgba(168, 85, 247, 0.3);
}

.cat-logistique {
  background: rgba(245, 158, 11, 0.14);
  color: #fbbf24;
  border: 1px solid rgba(245, 158, 11, 0.3);
}

.cat-frais_bancaires {
  background: rgba(234, 179, 8, 0.14);
  color: #facc15;
  border: 1px solid rgba(234, 179, 8, 0.3);
}

.cat-materiel {
  background: rgba(99, 102, 241, 0.14);
  color: #818cf8;
  border: 1px solid rgba(99, 102, 241, 0.3);
}

.cat-communication {
  background: rgba(20, 184, 166, 0.14);
  color: #2dd4bf;
  border: 1px solid rgba(20, 184, 166, 0.3);
}

.cat-autre {
  background: rgba(148, 163, 184, 0.14);
  color: #cbd5e1;
  border: 1px solid rgba(148, 163, 184, 0.3);
}

.beneficiaire-text {
  font-size: 0.825rem;
  font-weight: 500;
  color: var(--text-secondary);
}

.justif-link {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--primary);
  text-decoration: none;
  background: var(--primary-light);
  padding: 0.2rem 0.5rem;
  border-radius: var(--radius-sm);
  border: 1px solid rgba(0, 210, 255, 0.25);
  transition: all var(--transition-fast);
}

.justif-link:hover {
  background: rgba(0, 210, 255, 0.25);
}

.justif-ref {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
}

.amount-val {
  font-size: 0.95rem;
  font-weight: 700;
  letter-spacing: -0.01em;
}

.author-badge {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  white-space: nowrap;
}

.action-buttons {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
}

.btn-icon {
  background: none;
  border: 1px solid transparent;
  padding: 0.35rem;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--transition-fast);
  color: var(--text-muted);
}

.btn-edit-icon:hover {
  color: var(--primary);
  background: var(--primary-light);
  border-color: rgba(0, 210, 255, 0.3);
}

.btn-delete-icon:hover {
  color: var(--rose);
  background: var(--rose-bg);
  border-color: rgba(244, 63, 94, 0.3);
}

/* Modals */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(2, 6, 17, 0.85);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 1rem;
}

.modal-container {
  width: 100%;
  max-width: 580px;
  max-height: 90vh;
  overflow-y: auto;
  border: 1px solid rgba(0, 210, 255, 0.25);
  box-shadow: 0 20px 45px rgba(0, 0, 0, 0.7);
  padding: 1.75rem;
}

.modal-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--border-subtle);
}

.modal-title-wrap {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.modal-icon-box {
  width: 42px;
  height: 42px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.modal-icon-box.rose {
  background: rgba(244, 63, 94, 0.15);
  color: #f43f5e;
  border: 1px solid rgba(244, 63, 94, 0.35);
}

.btn-close-modal {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 0.3rem;
  border-radius: var(--radius-sm);
}

.btn-close-modal:hover {
  color: var(--text-main);
  background: rgba(255, 255, 255, 0.05);
}

.modal-body {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.modal-error-alert {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.75rem 1rem;
  border-radius: var(--radius-md);
  background: rgba(244, 63, 94, 0.14);
  border: 1px solid rgba(244, 63, 94, 0.4);
  color: #fb7185;
  font-size: 0.85rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.form-row {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}

.flex-1 {
  flex: 1;
  min-width: 220px;
}

.form-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.form-label.required::after {
  content: ' *';
  color: var(--rose);
}

.input-with-suffix {
  position: relative;
  display: flex;
  align-items: center;
}

.input-suffix {
  position: absolute;
  right: 1rem;
  color: var(--text-muted);
  font-size: 0.85rem;
  font-weight: 700;
  pointer-events: none;
}

.field-hint {
  font-size: 0.75rem;
  margin-top: 0.1rem;
}

.form-textarea {
  resize: vertical;
  min-height: 75px;
}

.modal-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.75rem;
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid var(--border-subtle);
}

/* Delete Modal Specifics */
.delete-modal {
  max-width: 440px;
  text-align: center;
  padding: 2rem 1.75rem;
}

.delete-icon-box {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: rgba(244, 63, 94, 0.15);
  border: 1px solid rgba(244, 63, 94, 0.35);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 1.25rem;
}

.delete-summary-card {
  margin: 1.25rem 0 1.5rem;
  padding: 0.9rem 1rem;
  border-radius: var(--radius-md);
  background: rgba(10, 20, 36, 0.6);
  border: 1px solid var(--border-subtle);
}

.delete-item-title {
  font-weight: 700;
  color: var(--text-main);
  margin-bottom: 0.35rem;
}

.delete-item-meta {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
}

.delete-modal-actions {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
}

.badge-rose {
  background: rgba(244, 63, 94, 0.15);
  color: #fb7185;
  border: 1px solid rgba(244, 63, 94, 0.3);
}

/* States */
.loading-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 4rem 2rem;
  gap: 1rem;
  color: var(--text-muted);
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 4rem 2rem;
  gap: 0.5rem;
}

.empty-icon-wrap {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 0.75rem;
}

.empty-icon-wrap.rose {
  background: rgba(244, 63, 94, 0.1);
  border: 1px solid rgba(244, 63, 94, 0.25);
}

.spin-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.animate-fade {
  animation: fadeIn 0.2s ease-out;
}

.animate-scale {
  animation: scaleIn 0.2s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes scaleIn {
  from { opacity: 0; transform: scale(0.96); }
  to { opacity: 1; transform: scale(1); }
}

/* Responsive */
@media (max-width: 768px) {
  .toolbar-top {
    flex-direction: column;
    align-items: stretch;
  }
  .search-box {
    width: 100%;
  }
  .category-select {
    width: 100%;
  }
  .period-pills {
    overflow-x: auto;
  }
}
</style>
