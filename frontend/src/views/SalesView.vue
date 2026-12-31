<template>
  <div class="sales-view">
    <!-- Primary Vendor Filter (Multi-user mode only) -->
    <div v-if="!SOLO_MODE" class="primary-vendor-bar card">
      <div class="vendor-bar-label">
        <Users :size="15" class="text-primary" />
        <label for="sales-primary-vendor" class="vendor-bar-title">Filtrer par vendeur / affilié</label>
        <span class="badge badge-primary">Prioritaire</span>
      </div>
      <div class="vendor-bar-controls">
        <select
          id="sales-primary-vendor"
          v-model="filters.vendeur"
          name="vendeur"
          class="form-select vendor-bar-select"
          @change="onFilterChange"
        >
          <option value="">Tous les vendeurs / affiliés</option>
          <option v-for="u in vendorsList" :key="u.id" :value="u.id">
            {{ u.prenom }} {{ u.nom }} ({{ u.role?.label || 'Vendeur' }})
          </option>
        </select>
        <button
          v-if="user?.id"
          type="button"
          class="btn btn-sm"
          :class="String(filters.vendeur) === String(user.id) ? 'btn-primary' : 'btn-secondary'"
          title="Afficher uniquement mes ventes"
          @click="toggleMySales"
        >
          <Zap :size="14" />
          <span>Mes ventes</span>
        </button>
      </div>
    </div>

    <!-- Compact Single-Row Toolbar & Collapsible Filter Drawer -->
    <div class="sales-toolbar-card card">
      <div class="toolbar-row">
        <!-- Search -->
        <div class="toolbar-search">
          <Search :size="15" class="search-icon" aria-hidden="true" />
          <label for="sales-search" class="sr-only">Rechercher une vente</label>
          <input
            id="sales-search"
            v-model="filters.search"
            name="search"
            type="text"
            class="form-input search-input"
            placeholder="Rechercher client, réf #, téléphone..."
            @input="onSearchInput"
          />
          <button
            v-if="filters.search"
            type="button"
            class="btn-clear-search"
            title="Effacer la recherche"
            aria-label="Effacer la recherche"
            @click="clearSearch"
          >
            <X :size="14" />
          </button>
        </div>

        <!-- Period Segmented Control -->
        <div class="period-segmented" role="group" aria-label="Période rapide">
          <button
            type="button"
            class="seg-btn"
            :class="{ active: activePeriodPreset === 'all' }"
            @click="setPeriodPreset('all')"
          >
            Tout
          </button>
          <button
            type="button"
            class="seg-btn"
            :class="{ active: activePeriodPreset === 'today' }"
            @click="setPeriodPreset('today')"
          >
            Auj.
          </button>
          <button
            type="button"
            class="seg-btn"
            :class="{ active: activePeriodPreset === '7d' }"
            @click="setPeriodPreset('7d')"
          >
            7j
          </button>
          <button
            type="button"
            class="seg-btn"
            :class="{ active: activePeriodPreset === 'month' }"
            @click="setPeriodPreset('month')"
          >
            Ce mois
          </button>
        </div>

        <!-- Filters Drawer Toggle -->
        <button
          type="button"
          class="btn btn-sm toolbar-filter-toggle"
          :class="showAdvancedFilters || activeAdvancedFilterCount > 0 ? 'btn-filter-active' : 'btn-secondary'"
          :aria-expanded="showAdvancedFilters"
          aria-controls="sales-advanced-filters"
          @click="showAdvancedFilters = !showAdvancedFilters"
        >
          <SlidersHorizontal :size="14" />
          <span>Filtres</span>
          <span v-if="activeAdvancedFilterCount > 0" class="filter-count-pill tabular-nums">
            {{ activeAdvancedFilterCount }}
          </span>
          <ChevronDown :size="13" class="toggle-chevron" :class="{ open: showAdvancedFilters }" />
        </button>

        <!-- Sort Select -->
        <div class="toolbar-sort">
          <label for="sales-sort" class="sr-only">Trier les ventes</label>
          <select
            id="sales-sort"
            v-model="sortSelectValue"
            name="sort"
            class="form-select sort-select"
            title="Trier les ventes"
            @change="onSortSelectChange"
          >
            <option value="date-desc">Date (récentes)</option>
            <option value="date-asc">Date (anciennes)</option>
            <option value="total-desc">Montant (décroissant)</option>
            <option value="total-asc">Montant (croissant)</option>
            <option value="client-asc">Client (A - Z)</option>
            <option value="client-desc">Client (Z - A)</option>
            <option v-if="!SOLO_MODE" value="vendeur-asc">Vendeur (A - Z)</option>
            <option v-if="!SOLO_MODE" value="vendeur-desc">Vendeur (Z - A)</option>
            <option value="reglement-asc">Règlement (A - Z)</option>
            <option value="provenance-asc">Provenance (A - Z)</option>
            <option value="id-desc">Réf (décroissante)</option>
            <option value="id-asc">Réf (croissante)</option>
          </select>
        </div>

        <!-- Compact Count / Total Badge -->
        <div class="toolbar-summary" :title="`${sortedSales.length} vente(s) · Total ${formatAriary(filteredSalesTotal)}`">
          <span class="summary-count tabular-nums">{{ sortedSales.length }} {{ sortedSales.length > 1 ? 'ventes' : 'vente' }}</span>
          <span class="summary-sep" aria-hidden="true">·</span>
          <span class="summary-total money text-emerald">{{ formatAriary(filteredSalesTotal) }}</span>
        </div>

        <!-- Single Primary Create Button -->
        <button
          v-if="isSuperAdmin"
          type="button"
          class="btn btn-primary btn-sm toolbar-cta"
          @click="openCreateSaleModal"
        >
          <Plus :size="15" />
          <span>Nouvelle Vente</span>
        </button>
        <div v-else class="admin-only-chip" title="Saisie réservée à l'administrateur">
          <Lock :size="12" class="text-muted" />
          <span>Admin</span>
        </div>
      </div>

      <!-- Collapsible Advanced Filters Drawer -->
      <div
        v-if="showAdvancedFilters"
        id="sales-advanced-filters"
        class="filters-drawer"
      >
        <div class="drawer-grid">
          <!-- Date Range -->
          <div class="drawer-field drawer-field-dates">
            <span class="drawer-label">Période personnalisée</span>
            <div class="date-range-group">
              <div class="date-input-wrap">
                <label for="sales-date-start" class="date-prefix">Du</label>
                <input
                  id="sales-date-start"
                  v-model="filters.date_debut"
                  name="date_debut"
                  type="date"
                  class="form-input drawer-control"
                  @change="onCustomDateChange"
                />
              </div>
              <div class="date-input-wrap">
                <label for="sales-date-end" class="date-prefix">Au</label>
                <input
                  id="sales-date-end"
                  v-model="filters.date_fin"
                  name="date_fin"
                  type="date"
                  class="form-input drawer-control"
                  @change="onCustomDateChange"
                />
              </div>
            </div>
          </div>

          <!-- Provenances MultiSelect -->
          <div class="drawer-field">
            <span class="drawer-label">Provenances</span>
            <MultiSelectDropdown
              v-model="filters.provenances"
              :options="provenanceOptions"
              label="Provenances"
              placeholder="Toutes provenances"
              :icon="Globe"
              @change="onFilterChange"
            />
          </div>

          <!-- Règlements MultiSelect -->
          <div class="drawer-field">
            <span class="drawer-label">Règlements</span>
            <MultiSelectDropdown
              v-model="filters.methodes_paiement"
              :options="paymentMethodOptions"
              label="Règlements"
              placeholder="Tous règlements"
              :icon="CreditCard"
              @change="onFilterChange"
            />
          </div>

          <!-- Client Select -->
          <div class="drawer-field">
            <label for="sales-filter-client" class="drawer-label">Client</label>
            <select
              id="sales-filter-client"
              v-model="filters.client"
              name="client"
              class="form-select drawer-control"
              @change="onFilterChange"
            >
              <option value="">Tous les clients</option>
              <option v-for="c in clientsList" :key="c.id" :value="c.id">{{ c.nom }}</option>
            </select>
          </div>

          <!-- Fournisseur Select -->
          <div class="drawer-field">
            <label for="sales-filter-supplier" class="drawer-label">Fournisseur</label>
            <select
              id="sales-filter-supplier"
              v-model="filters.fournisseur"
              name="fournisseur"
              class="form-select drawer-control"
              @change="onFilterChange"
            >
              <option value="">Tous les fournisseurs</option>
              <option v-for="f in suppliersList" :key="f.id" :value="f.id">{{ f.nom }}</option>
            </select>
          </div>

          <!-- Montant Range -->
          <div class="drawer-field drawer-field-amount">
            <span class="drawer-label">Montant (Ar)</span>
            <div class="amount-range-group">
              <div class="amount-input-wrap">
                <label for="sales-amount-min" class="sr-only">Montant minimum</label>
                <input
                  id="sales-amount-min"
                  v-model="filters.montant_min"
                  name="montant_min"
                  type="number"
                  min="0"
                  step="1000"
                  class="form-input drawer-control money"
                  placeholder="Min"
                  @change="onFilterChange"
                />
              </div>
              <span class="range-dash" aria-hidden="true">-</span>
              <div class="amount-input-wrap">
                <label for="sales-amount-max" class="sr-only">Montant maximum</label>
                <input
                  id="sales-amount-max"
                  v-model="filters.montant_max"
                  name="montant_max"
                  type="number"
                  min="0"
                  step="1000"
                  class="form-input drawer-control money"
                  placeholder="Max"
                  @change="onFilterChange"
                />
              </div>
            </div>
          </div>
        </div>

        <div class="drawer-footer">
          <span class="text-xs text-muted">
            Combinez plusieurs critères pour affiner l'historique des transactions.
          </span>
          <button
            type="button"
            class="btn btn-ghost btn-xs"
            :disabled="!hasActiveFilters"
            @click="resetFilters"
          >
            <RotateCcw :size="13" />
            <span>Réinitialiser</span>
          </button>
        </div>
      </div>

      <!-- Active Filter Chips Strip (Only visible when filters are active) -->
      <div v-if="hasActiveFilters" class="active-chips-strip">
        <span v-if="!SOLO_MODE && activeFilterVendorName" class="filter-chip">
          <Users :size="11" class="text-primary" />
          <span>Vendeur : <strong>{{ activeFilterVendorName }}</strong></span>
          <button type="button" class="chip-remove" aria-label="Retirer filtre vendeur" @click="filters.vendeur = ''; onFilterChange()">
            <X :size="11" />
          </button>
        </span>

        <span v-if="filters.search" class="filter-chip">
          <Search :size="11" class="text-primary" />
          <span>Recherche : <strong>{{ filters.search }}</strong></span>
          <button type="button" class="chip-remove" aria-label="Retirer recherche" @click="clearSearch">
            <X :size="11" />
          </button>
        </span>

        <span v-if="activePeriodPreset !== 'all'" class="filter-chip">
          <Calendar :size="11" class="text-primary" />
          <span>Période : <strong>{{ activePeriodLabel }}</strong></span>
          <button type="button" class="chip-remove" aria-label="Retirer filtre période" @click="setPeriodPreset('all')">
            <X :size="11" />
          </button>
        </span>

        <span v-if="activeClientName" class="filter-chip">
          <User :size="11" class="text-primary" />
          <span>Client : <strong>{{ activeClientName }}</strong></span>
          <button type="button" class="chip-remove" aria-label="Retirer filtre client" @click="filters.client = ''; onFilterChange()">
            <X :size="11" />
          </button>
        </span>

        <span
          v-for="pId in filters.provenances"
          :key="'chip-prov-' + pId"
          class="filter-chip"
          :style="{
            borderColor: getProvenanceStyle(getProvenanceLabel(pId)).border,
            color: getProvenanceStyle(getProvenanceLabel(pId)).text
          }"
        >
          <span class="chip-dot" :style="{ backgroundColor: getProvenanceStyle(getProvenanceLabel(pId)).dot }"></span>
          <span>{{ getProvenanceLabel(pId) }}</span>
          <button type="button" class="chip-remove" aria-label="Retirer filtre provenance" @click="removeProvenanceFilter(pId)">
            <X :size="11" />
          </button>
        </span>

        <span
          v-for="mId in filters.methodes_paiement"
          :key="'chip-pay-' + mId"
          class="filter-chip"
        >
          <CreditCard :size="11" class="text-primary" />
          <span>{{ getPaymentMethodLabel(mId) }}</span>
          <button type="button" class="chip-remove" aria-label="Retirer filtre règlement" @click="removePaymentFilter(mId)">
            <X :size="11" />
          </button>
        </span>

        <span v-if="activeSupplierName" class="filter-chip">
          <Truck :size="11" class="text-primary" />
          <span>Fournisseur : <strong>{{ activeSupplierName }}</strong></span>
          <button type="button" class="chip-remove" aria-label="Retirer filtre fournisseur" @click="filters.fournisseur = ''; onFilterChange()">
            <X :size="11" />
          </button>
        </span>

        <span v-if="filters.montant_min || filters.montant_max" class="filter-chip">
          <span>Montant : <strong class="money">{{ formatAmountRange(filters.montant_min, filters.montant_max) }}</strong></span>
          <button type="button" class="chip-remove" aria-label="Retirer filtre montant" @click="filters.montant_min = ''; filters.montant_max = ''; onFilterChange()">
            <X :size="11" />
          </button>
        </span>

        <button type="button" class="chips-clear-all" @click="resetFilters">
          <RotateCcw :size="11" />
          <span>Tout effacer</span>
        </button>
      </div>
    </div>

    <!-- Sales Table -->
    <div class="table-card card p-0">
      <div class="table-container sales-table-scroll">
        <table class="data-table sales-data-table" :class="{ 'solo-table': SOLO_MODE }">
          <colgroup>
            <col class="col-ref" />
            <col class="col-date" />
            <col class="col-client" />
            <col v-if="!SOLO_MODE" class="col-vendor" />
            <col class="col-articles" />
            <col class="col-payment" />
            <col class="col-total" />
            <col class="col-actions" />
          </colgroup>
          <thead>
            <tr>
              <th class="sortable-th" title="Trier par référence" @click="toggleSort('id')">
                <div class="th-content">
                  <span># Réf</span>
                  <ArrowUp v-if="currentSort.field === 'id' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                  <ArrowDown v-else-if="currentSort.field === 'id' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                  <ArrowUpDown v-else :size="11" class="sort-idle" />
                </div>
              </th>
              <th class="sortable-th" title="Trier par date" @click="toggleSort('date')">
                <div class="th-content">
                  <span>Date</span>
                  <ArrowUp v-if="currentSort.field === 'date' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                  <ArrowDown v-else-if="currentSort.field === 'date' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                  <ArrowUpDown v-else :size="11" class="sort-idle" />
                </div>
              </th>
              <th class="sortable-th" title="Trier par client" @click="toggleSort('client')">
                <div class="th-content">
                  <span>Client</span>
                  <ArrowUp v-if="currentSort.field === 'client' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                  <ArrowDown v-else-if="currentSort.field === 'client' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                  <ArrowUpDown v-else :size="11" class="sort-idle" />
                </div>
              </th>
              <th v-if="!SOLO_MODE" class="sortable-th" title="Trier par vendeur" @click="toggleSort('vendeur')">
                <div class="th-content">
                  <span>Vendeur / Affilié</span>
                  <ArrowUp v-if="currentSort.field === 'vendeur' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                  <ArrowDown v-else-if="currentSort.field === 'vendeur' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                  <ArrowUpDown v-else :size="11" class="sort-idle" />
                </div>
              </th>
              <th class="sortable-th" title="Trier par nombre d'articles" @click="toggleSort('articles')">
                <div class="th-content">
                  <span>Articles</span>
                  <ArrowUp v-if="currentSort.field === 'articles' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                  <ArrowDown v-else-if="currentSort.field === 'articles' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                  <ArrowUpDown v-else :size="11" class="sort-idle" />
                </div>
              </th>
              <th class="sortable-th" title="Trier par règlement" @click="toggleSort('reglement')">
                <div class="th-content">
                  <span>Règlement</span>
                  <ArrowUp v-if="currentSort.field === 'reglement' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                  <ArrowDown v-else-if="currentSort.field === 'reglement' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                  <ArrowUpDown v-else :size="11" class="sort-idle" />
                </div>
              </th>
              <th class="sortable-th th-right" title="Trier par total" @click="toggleSort('total')">
                <div class="th-content th-content-end">
                  <span>Total</span>
                  <ArrowUp v-if="currentSort.field === 'total' && currentSort.direction === 'asc'" :size="12" class="sort-active" />
                  <ArrowDown v-else-if="currentSort.field === 'total' && currentSort.direction === 'desc'" :size="12" class="sort-active" />
                  <ArrowUpDown v-else :size="11" class="sort-idle" />
                </div>
              </th>
              <th class="th-sticky-actions">Actions</th>
            </tr>
          </thead>

          <!-- Loading Skeletons (6 rows) -->
          <tbody v-if="loading">
            <tr v-for="n in 6" :key="'skel-' + n" class="skeleton-row">
              <td>
                <span class="skeleton-bar" style="width: 52px; height: 14px;"></span>
                <span class="skeleton-bar mt-1" style="width: 70px; height: 12px;"></span>
              </td>
              <td>
                <span class="skeleton-bar" style="width: 68px; height: 14px;"></span>
                <span class="skeleton-bar mt-1" style="width: 40px; height: 11px;"></span>
              </td>
              <td>
                <span class="skeleton-bar" style="width: 72%; height: 14px;"></span>
                <span class="skeleton-bar mt-1" style="width: 52%; height: 11px;"></span>
              </td>
              <td v-if="!SOLO_MODE">
                <span class="skeleton-bar" style="width: 70%; height: 14px;"></span>
              </td>
              <td>
                <span class="skeleton-bar" style="width: 80%; height: 14px;"></span>
              </td>
              <td>
                <span class="skeleton-bar" style="width: 76px; height: 20px; border-radius: 9999px;"></span>
              </td>
              <td>
                <span class="skeleton-bar" style="width: 88px; height: 14px; margin-left: auto;"></span>
              </td>
              <td class="td-sticky-actions">
                <div class="actions-cell-group">
                  <span class="skeleton-bar" style="width: 30px; height: 30px; border-radius: 6px;"></span>
                  <span class="skeleton-bar" style="width: 30px; height: 30px; border-radius: 6px;"></span>
                  <span class="skeleton-bar" style="width: 30px; height: 30px; border-radius: 6px;"></span>
                </div>
              </td>
            </tr>
          </tbody>

          <!-- Data Rows -->
          <tbody v-else-if="paginatedSales.length > 0">
            <tr v-for="vente in paginatedSales" :key="vente.id">
              <!-- # Réf -->
              <td>
                <div class="sale-ref-col">
                  <span class="font-mono font-bold text-primary tabular-nums">#{{ vente.id }}</span>
                  <span
                    v-if="getSaleSuppliersSummary(vente).length || getSaleOrderNumbersSummary(vente).length"
                    class="supplier-chip"
                    :title="getSupplierBadgeTitle(vente)"
                  >
                    <Truck v-if="getSaleSuppliersSummary(vente).length" :size="10" class="flex-shrink-0" />
                    <Tag v-else :size="10" class="flex-shrink-0" />
                    <span class="truncate">{{ getCompactSupplierLabel(vente) }}</span>
                  </span>
                </div>
              </td>

              <!-- Date -->
              <td>
                <div class="date-cell">
                  <span class="date-main tabular-nums">{{ formatShortDate(vente.date) }}</span>
                  <span class="date-time tabular-nums">{{ formatShortTime(vente.date) }}</span>
                </div>
              </td>

              <!-- Client -->
              <td>
                <div class="client-cell">
                  <span class="client-name truncate" :title="vente.client?.nom || ''">
                    {{ vente.client?.nom || 'Client inconnu' }}
                  </span>
                  <div class="client-sub">
                    <span v-if="vente.client?.numero" class="client-phone truncate">{{ vente.client.numero }}</span>
                    <span v-else class="client-phone muted-italic">Sans tél.</span>
                    <span
                      v-if="vente.client?.provenance?.label"
                      class="badge prov-badge"
                      :style="{
                        backgroundColor: getProvenanceStyle(vente.client.provenance.label).bg,
                        color: getProvenanceStyle(vente.client.provenance.label).text,
                        borderColor: getProvenanceStyle(vente.client.provenance.label).border
                      }"
                    >
                      {{ vente.client.provenance.label }}
                    </span>
                  </div>
                </div>
              </td>

              <!-- Vendeur / Affilié (multi-user only) -->
              <td v-if="!SOLO_MODE">
                <div class="vendor-cell">
                  <span class="vendor-name truncate">{{ vente.user_affilie?.prenom }} {{ vente.user_affilie?.nom }}</span>
                  <span class="vendor-role">{{ vente.user_affilie?.role?.label || 'Vendeur' }}</span>
                </div>
              </td>

              <!-- Articles -->
              <td>
                <div class="articles-cell" :title="getArticlesTooltip(vente)">
                  <span class="article-first truncate">{{ getFirstArticleName(vente) }}</span>
                  <span v-if="getExtraArticlesCount(vente) > 0" class="badge badge-neutral article-extra-badge tabular-nums">
                    +{{ getExtraArticlesCount(vente) }}
                  </span>
                </div>
              </td>

              <!-- Règlement -->
              <td>
                <span class="badge badge-primary payment-badge truncate" :title="vente.methode_paiement?.label || ''">
                  {{ vente.methode_paiement?.label || '-' }}
                </span>
              </td>

              <!-- Total -->
              <td class="td-total">
                <div class="table-total-cell">
                  <span class="money font-bold text-emerald">{{ formatAriary(vente.total) }}</span>
                  <span
                    v-if="Number(vente.total_remises || 0) > 0"
                    class="table-discount-badge money"
                    :title="`Remise totale : −${formatAriary(vente.total_remises)}`"
                  >
                    −{{ formatAriary(vente.total_remises) }}
                  </span>
                </div>
              </td>

              <!-- Actions (Sticky Right) -->
              <td class="td-sticky-actions">
                <div class="actions-cell-group">
                  <button
                    type="button"
                    class="btn-icon action-btn"
                    title="Détails & Guides"
                    aria-label="Voir les détails et guides"
                    @click="openDetailModal(vente)"
                  >
                    <FileText :size="14" />
                  </button>
                  <button
                    v-if="canEditSale(vente)"
                    type="button"
                    class="btn-icon action-btn"
                    title="Modifier"
                    aria-label="Modifier la vente"
                    @click="openEditSaleModal(vente)"
                  >
                    <Pencil :size="14" />
                  </button>
                  <button
                    v-if="isSuperAdmin"
                    type="button"
                    class="btn-icon action-btn-danger"
                    title="Supprimer"
                    aria-label="Supprimer la vente"
                    @click="requestDeleteSale(vente)"
                  >
                    <Trash2 :size="14" />
                  </button>
                </div>
              </td>
            </tr>
          </tbody>

          <!-- Empty State -->
          <tbody v-else>
            <tr>
              <td :colspan="SOLO_MODE ? 7 : 8" class="empty-cell">
                <div class="empty-state">
                  <div class="empty-icon-well" aria-hidden="true">
                    <ShoppingCart :size="22" />
                  </div>
                  <p class="empty-title">Aucune vente trouvée</p>
                  <p class="empty-subtitle">
                    {{ hasActiveFilters
                      ? 'Essayez de modifier ou réinitialiser vos filtres actifs.'
                      : 'Enregistrez votre première vente pour suivre vos revenus.' }}
                  </p>
                  <div class="empty-actions">
                    <button
                      v-if="hasActiveFilters"
                      type="button"
                      class="btn btn-secondary btn-sm"
                      @click="resetFilters"
                    >
                      <RotateCcw :size="14" />
                      <span>Réinitialiser les filtres</span>
                    </button>
                    <button
                      v-if="isSuperAdmin"
                      type="button"
                      class="btn btn-primary btn-sm"
                      @click="openCreateSaleModal"
                    >
                      <Plus :size="15" />
                      <span>Nouvelle Vente</span>
                    </button>
                  </div>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Pagination -->
    <PaginationBar
      v-if="!loading && sortedSales.length > 0"
      v-model:page="currentPage"
      v-model:page-size="pageSize"
      :total="sortedSales.length"
    />

    <!-- MODAL: Nouvelle / Modifier Vente -->
    <BaseModal
      v-model="showCreateModal"
      size="xl"
      :persistent="submitting"
    >
      <template #header>
        <div class="sale-modal-header-left">
          <div class="modal-icon-well" aria-hidden="true">
            <Pencil v-if="isEditing" :size="18" />
            <ShoppingCart v-else :size="18" />
          </div>
          <div class="sale-modal-heading">
            <h3 class="sale-modal-title">
              {{ isEditing ? `Modifier la vente #${editingSaleId}` : 'Nouvelle vente' }}
            </h3>
            <p class="sale-modal-subtitle">
              {{ isEditing
                ? 'Ajustez le client, la date, le règlement ou les lignes de la transaction.'
                : 'Sélectionnez le client, les produits et validez la transaction.' }}
            </p>
          </div>
        </div>
        <button
          type="button"
          class="modal-close-btn"
          :disabled="submitting"
          aria-label="Fermer"
          title="Fermer"
          @click="showCreateModal = false"
        >
          <X :size="16" />
        </button>
      </template>

      <form id="sale-form" class="sale-form" @submit.prevent="submitCreateSale">
        <!-- Primary Metadata Row: 3 columns in SOLO_MODE, 2x2 grid otherwise -->
        <div class="sale-fields-grid" :class="{ 'is-solo-grid': SOLO_MODE }">
          <!-- Client * + Quick Add -->
          <div class="form-group mb-0">
            <div class="field-label-row">
              <span class="form-label mb-0">Client *</span>
              <button
                type="button"
                class="field-action-btn"
                title="Créer un nouveau client rapidement"
                @click="openQuickClientModal"
              >
                <Plus :size="12" />
                <span>Nouveau</span>
              </button>
            </div>
            <SearchableSelect
              id="sale-client-select"
              v-model="form.client_id"
              :options="clientOptions"
              placeholder="Choisir le client..."
              search-placeholder="Rechercher (nom, tél.)..."
              required
            />
          </div>

          <!-- Date & heure * + Maintenant chip -->
          <div class="form-group mb-0">
            <div class="field-label-row">
              <label for="sale-date-input" class="form-label mb-0">Date & heure *</label>
              <button
                type="button"
                class="field-chip-btn"
                title="Définir à la date et heure actuelles"
                @click="form.date = getLocalDateTimeString()"
              >
                <Clock :size="11" />
                <span>Maintenant</span>
              </button>
            </div>
            <input
              id="sale-date-input"
              v-model="form.date"
              name="date"
              type="datetime-local"
              required
              class="form-input w-full"
            />
          </div>

          <!-- Règlement * + Gérer link -->
          <div class="form-group mb-0">
            <div class="field-label-row">
              <span class="form-label mb-0">Règlement *</span>
              <router-link
                to="/paiements"
                target="_blank"
                class="field-action-link"
                title="Gérer les modes de règlement"
              >
                <ExternalLink :size="11" />
                <span>Gérer</span>
              </router-link>
            </div>
            <SearchableSelect
              id="sale-payment-select"
              v-model="form.methode_paiement_id"
              :options="paymentMethodOptions"
              placeholder="Choisir le règlement..."
              search-placeholder="Rechercher mode..."
              hide-subtitle-in-trigger
              required
            />
          </div>

          <!-- Vendeur / Affilié (multi-user only) -->
          <div v-if="!SOLO_MODE" class="form-group mb-0">
            <div class="field-label-row">
              <span class="form-label mb-0">Vendeur / Affilié *</span>
            </div>
            <SearchableSelect
              id="sale-vendor-select"
              v-model="form.user_affilie_id"
              :options="vendorOptions"
              placeholder="Choisir le vendeur..."
              search-placeholder="Rechercher un vendeur..."
            />
          </div>
        </div>

        <!-- Global Supplier Row (Clean 2-col layout) -->
        <div class="global-supplier-panel">
          <div class="form-group mb-0">
            <div class="field-label-row">
              <span class="form-label mb-0 label-with-icon">
                <Truck :size="13" class="text-primary flex-shrink-0" />
                <span>Fournisseur global</span>
              </span>
              <div class="label-actions-inline">
                <button
                  v-if="form.fournisseur_id && form.articles.length > 1"
                  type="button"
                  class="field-action-btn"
                  title="Appliquer ce fournisseur et ce numéro à toutes les lignes"
                  @click="applyGlobalSupplierToAll"
                >
                  <ArrowDownToLine :size="11" />
                  <span>Appliquer à tous</span>
                </button>
                <button
                  type="button"
                  class="field-action-btn"
                  title="Créer un nouveau fournisseur rapidement"
                  @click="openQuickSupplierModal"
                >
                  <Plus :size="12" />
                  <span>Nouveau</span>
                </button>
              </div>
            </div>
            <SearchableSelect
              id="sale-supplier-global"
              v-model="form.fournisseur_id"
              :options="supplierOptions"
              placeholder="Optionnel (ex: Kinguin, G2A...)"
              search-placeholder="Rechercher un fournisseur..."
              allow-clear
              @change="onGlobalSupplierChange"
            />
          </div>

          <div class="form-group mb-0">
            <div class="field-label-row">
              <label for="sale-order-num-global" class="form-label mb-0 label-with-icon">
                <Tag :size="13" class="text-primary flex-shrink-0" />
                <span>N° Commande global</span>
              </label>
              <span class="field-optional-tag">Optionnel</span>
            </div>
            <input
              id="sale-order-num-global"
              v-model="form.numero_commande_fournisseur"
              name="numero_commande_fournisseur"
              type="text"
              class="form-input font-mono w-full"
              placeholder="Ex: CMD-98412"
            />
          </div>
        </div>

        <!-- Articles Table Card with Collapsible Per-Line Supplier Row -->
        <div class="sale-items-card">
          <div class="sale-items-header">
            <div class="sale-items-title">
              <Package :size="15" class="text-primary" />
              <span>Articles & Licences</span>
              <span class="badge badge-primary tabular-nums">
                {{ form.articles.length }} {{ form.articles.length > 1 ? 'lignes' : 'ligne' }}
              </span>
            </div>
            <button type="button" class="btn btn-secondary btn-xs" @click="addArticleLine">
              <Plus :size="13" />
              <span>Ajouter un produit</span>
            </button>
          </div>

          <div class="sale-items-head">
            <span>Produit / Licence *</span>
            <span class="text-center">Qté *</span>
            <span>Prix unitaire (Ar) *</span>
            <span class="text-right">Sous-total</span>
            <span></span>
          </div>

          <div class="sale-items-body">
            <div
              v-for="(line, idx) in form.articles"
              :key="'art-line-' + idx"
              class="sale-item-group"
            >
              <div class="sale-item-row">
                <div class="item-col-product">
                  <span class="sr-only">Produit ligne {{ idx + 1 }}</span>
                  <SearchableSelect
                    :id="`sale-line-prod-${idx}`"
                    v-model="line.produit_id"
                    :options="productOptions"
                    placeholder="Sélectionner un produit..."
                    search-placeholder="Rechercher un logiciel..."
                    compact
                    required
                    @change="onProductSelect(line)"
                  />
                </div>

                <div class="item-col-qty">
                  <label :for="`sale-line-qty-${idx}`" class="sr-only">Quantité ligne {{ idx + 1 }}</label>
                  <input
                    :id="`sale-line-qty-${idx}`"
                    v-model.number="line.quantite"
                    :name="`quantite_${idx}`"
                    type="number"
                    min="1"
                    required
                    class="form-input text-center tabular-nums w-full"
                  />
                </div>

                <div class="item-col-price">
                  <label :for="`sale-line-price-${idx}`" class="sr-only">Prix unitaire ligne {{ idx + 1 }}</label>
                  <input
                    :id="`sale-line-price-${idx}`"
                    v-model.number="line.prix_unitaire"
                    :name="`prix_unitaire_${idx}`"
                    type="number"
                    min="0"
                    step="100"
                    required
                    class="form-input money w-full"
                    placeholder="Prix unitaire"
                  />
                  <button
                    v-if="getActivePrice(line.produit_id) !== null && line.prix_unitaire !== Number(getActivePrice(line.produit_id))"
                    type="button"
                    class="price-reset-btn"
                    title="Rétablir au prix actif du catalogue"
                    @click="resetToActivePrice(line)"
                  >
                    <RotateCcw :size="10" />
                    <span class="money">Prix actif : {{ formatAriary(getActivePrice(line.produit_id)) }}</span>
                  </button>
                </div>

                <div class="item-col-subtotal money">
                  <span v-if="getLineDiscountAmount(line) > 0" class="subtotal-gross tabular-nums">
                    {{ formatAriary(getLineGross(line)) }}
                  </span>
                  <span class="subtotal-net tabular-nums">{{ formatAriary(getLineNet(line)) }}</span>
                </div>

                <div class="item-col-remove">
                  <button
                    v-if="form.articles.length > 1"
                    type="button"
                    class="btn-icon action-btn-danger"
                    title="Retirer cette ligne"
                    aria-label="Retirer cette ligne"
                    @click="removeArticleLine(idx)"
                  >
                    <Trash2 :size="14" />
                  </button>
                </div>
              </div>

              <!-- Collapsible Per-Line Supplier & Discount Toggles -->
              <div class="line-supplier-toggle-row">
                <button
                  type="button"
                  class="line-supplier-toggle-btn"
                  :class="{ expanded: line.showSupplier }"
                  @click="line.showSupplier = !line.showSupplier"
                >
                  <ChevronDown v-if="line.showSupplier" :size="12" />
                  <Plus v-else :size="12" />
                  <span>Fournisseur / N° Cmd</span>
                  <span
                    v-if="!line.showSupplier && (line.fournisseur_id || line.numero_commande_fournisseur)"
                    class="line-supplier-dot"
                    aria-hidden="true"
                  ></span>
                </button>

                <button
                  type="button"
                  class="line-discount-toggle-btn"
                  :class="{ expanded: line.showDiscount, active: getLineDiscountAmount(line) > 0 }"
                  @click="line.showDiscount = !line.showDiscount"
                >
                  <Percent v-if="line.remise_type === 'percent'" :size="12" />
                  <Tag v-else :size="12" />
                  <span v-if="getLineDiscountAmount(line) > 0" class="money">
                    −{{ formatAriary(getLineDiscountAmount(line)) }}
                  </span>
                  <span v-else>Remise</span>
                </button>
              </div>

              <div v-if="line.showDiscount" class="line-discount-bar">
                <div class="line-disc-field line-disc-type">
                  <label :for="`sale-line-disc-type-${idx}`" class="sr-only">Type de remise ligne {{ idx + 1 }}</label>
                  <select
                    :id="`sale-line-disc-type-${idx}`"
                    :name="`remise_type_${idx}`"
                    :value="line.remise_type"
                    class="form-select line-sup-control"
                    @change="onLineDiscountTypeChange(line, $event.target.value)"
                  >
                    <option value="none">Aucune</option>
                    <option value="percent">%</option>
                    <option value="manual_total">Prix final (Ar)</option>
                    <option value="fixed">Montant (Ar)</option>
                  </select>
                </div>

                <div v-if="line.remise_type !== 'none'" class="line-disc-field line-disc-val">
                  <label :for="`sale-line-disc-val-${idx}`" class="sr-only">Valeur remise ligne {{ idx + 1 }}</label>
                  <input
                    :id="`sale-line-disc-val-${idx}`"
                    v-model.number="line.remise_valeur"
                    :name="`remise_valeur_${idx}`"
                    type="number"
                    min="0"
                    :max="line.remise_type === 'percent' ? 100 : getLineGross(line)"
                    :step="line.remise_type === 'percent' ? '0.5' : '100'"
                    class="form-input money line-sup-control"
                    :class="{ 'is-invalid': Boolean(getLineDiscountError(line)) }"
                    :placeholder="line.remise_type === 'percent' ? 'Ex: 10' : 'Montant en Ar'"
                  />
                </div>

                <div v-if="line.remise_type !== 'none'" class="line-disc-preview">
                  <span v-if="getLineDiscountError(line)" class="disc-error-inline">
                    <AlertTriangle :size="12" />
                    <span>{{ getLineDiscountError(line) }}</span>
                  </span>
                  <span v-else-if="getLineDiscountAmount(line) > 0" class="disc-preview-pill money">
                    −{{ formatAriary(getLineDiscountAmount(line)) }}
                    <template v-if="line.remise_type !== 'percent' && getLineGross(line) > 0">
                      ({{ ((getLineDiscountAmount(line) / getLineGross(line)) * 100).toFixed(1) }}%)
                    </template>
                    <template v-else-if="line.remise_type === 'percent'">
                      ({{ Number(line.remise_valeur || 0) }}%)
                    </template>
                  </span>
                  <span v-else class="text-xs text-muted">Aucune réduction</span>
                </div>
              </div>

              <div v-if="line.showSupplier" class="line-supplier-fields">
                <div class="line-sup-field">
                  <label :for="`sale-line-sup-${idx}`" class="sr-only">Fournisseur ligne {{ idx + 1 }}</label>
                  <select
                    :id="`sale-line-sup-${idx}`"
                    v-model="line.fournisseur_id"
                    :name="`fournisseur_${idx}`"
                    class="form-select line-sup-control"
                  >
                    <option :value="null">Fournisseur spécifique (optionnel)</option>
                    <option v-for="s in suppliersList" :key="s.id" :value="s.id">
                      {{ s.nom }}
                    </option>
                  </select>
                </div>
                <div class="line-sup-field line-sup-order-wrap">
                  <Tag :size="12" class="line-sup-icon text-muted" aria-hidden="true" />
                  <label :for="`sale-line-ord-${idx}`" class="sr-only">N° commande fournisseur ligne {{ idx + 1 }}</label>
                  <input
                    :id="`sale-line-ord-${idx}`"
                    v-model="line.numero_commande_fournisseur"
                    :name="`numero_commande_fournisseur_${idx}`"
                    type="text"
                    class="form-input font-mono line-sup-control line-sup-order-input"
                    placeholder="N° Commande (ex: CMD-1234)"
                  />
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Order-Level Discount Bar -->
        <div class="order-discount-panel">
          <div class="order-discount-top">
            <div class="order-discount-title-wrap">
              <Tag :size="14" class="text-primary" />
              <span class="order-discount-title">Remise globale sur la commande</span>
              <span
                v-if="computedOrderDiscountAmount > 0"
                class="disc-preview-pill money"
              >
                −{{ formatAriary(computedOrderDiscountAmount) }}
                <template v-if="computedSubtotal > 0">
                  ({{ ((computedOrderDiscountAmount / computedSubtotal) * 100).toFixed(1) }}%)
                </template>
              </span>
            </div>

            <div class="discount-segmented" role="group" aria-label="Mode de remise commande">
              <button
                v-for="opt in DISCOUNT_TYPE_OPTIONS"
                :key="opt.value"
                type="button"
                class="disc-seg-btn"
                :class="{ active: form.remise_type === opt.value }"
                @click="setOrderDiscountType(opt.value)"
              >
                {{ opt.label }}
              </button>
            </div>
          </div>

          <div v-if="form.remise_type !== 'none'" class="order-discount-body">
            <div class="order-disc-value-group">
              <label for="sale-order-discount-value" class="form-label mb-0">
                {{ orderDiscountValueLabel }}
              </label>
              <div class="order-disc-input-row">
                <input
                  id="sale-order-discount-value"
                  v-model.number="form.remise_valeur"
                  name="remise_valeur"
                  type="number"
                  min="0"
                  :max="form.remise_type === 'percent' ? 100 : computedSubtotal"
                  :step="form.remise_type === 'percent' ? '0.5' : '100'"
                  class="form-input money order-disc-input"
                  :class="{ 'is-invalid': Boolean(orderDiscountError) }"
                  :placeholder="form.remise_type === 'percent' ? 'Ex: 10' : 'Montant en Ar'"
                />
                <div v-if="form.remise_type === 'percent'" class="percent-chips">
                  <button
                    v-for="pct in [5, 10, 15]"
                    :key="pct"
                    type="button"
                    class="percent-chip-btn tabular-nums"
                    :class="{ active: Number(form.remise_valeur) === pct }"
                    @click="form.remise_valeur = pct"
                  >
                    {{ pct }}%
                  </button>
                </div>
              </div>
              <p v-if="orderDiscountError" class="disc-error-msg">
                <AlertTriangle :size="12" />
                <span>{{ orderDiscountError }}</span>
              </p>
            </div>

            <div class="order-disc-motif-group">
              <label for="sale-order-discount-motif" class="form-label mb-0">Motif de la remise</label>
              <input
                id="sale-order-discount-motif"
                v-model="form.remise_motif"
                name="remise_motif"
                type="text"
                maxlength="200"
                class="form-input w-full"
                placeholder="Ex: Client fidèle, Pack Windows + Office..."
              />
            </div>
          </div>
        </div>
      </form>

      <!-- Always-Visible Sticky Footer -->
      <template #footer>
        <div class="sale-footer-layout">
          <div class="sale-footer-summary">
            <div class="sale-total-block">
              <div v-if="computedTotalDiscounts > 0" class="sale-total-breakdown">
                <span class="breakdown-item">
                  Sous-total : <strong class="money">{{ formatAriary(computedGrossTotal) }}</strong>
                </span>
                <span class="breakdown-sep" aria-hidden="true">·</span>
                <span class="breakdown-item breakdown-discount">
                  Remises : <strong class="money">−{{ formatAriary(computedTotalDiscounts) }}</strong>
                </span>
              </div>
              <div class="sale-net-row">
                <span class="sale-total-label">Total Net à Payer</span>
                <span class="sale-total-value money text-emerald">{{ formatAriary(computedTotal) }}</span>
              </div>
            </div>

            <div
              v-if="hasSelectedProducts"
              class="margin-guardrail-pill"
              :class="`is-${marginBadgeState}`"
              :title="`Coût d'achat estimé : ${formatAriary(computedTotalCost)} · Taux de marge : ${computedMarginRate.toFixed(1)}%`"
            >
              <TrendingDown v-if="marginBadgeState === 'loss'" :size="14" />
              <AlertTriangle v-else-if="marginBadgeState === 'low'" :size="14" />
              <TrendingUp v-else :size="14" />
              <span v-if="marginBadgeState === 'loss'" class="money">
                Perte : −{{ formatAriary(Math.abs(computedEstimatedMargin)) }}
              </span>
              <span v-else class="money">
                Marge estimée : +{{ formatAriary(computedEstimatedMargin) }}
              </span>
            </div>
          </div>

          <div class="sale-footer-actions">
            <button
              type="button"
              class="btn btn-secondary"
              :disabled="submitting"
              @click="showCreateModal = false"
            >
              Annuler
            </button>
            <button
              type="submit"
              form="sale-form"
              class="btn btn-success"
              :disabled="submitting || hasDiscountValidationError || computedGrossTotal <= 0"
            >
              <Check :size="16" />
              <span v-if="submitting">{{ isEditing ? 'Enregistrement...' : 'Validation...' }}</span>
              <span v-else>{{ isEditing ? 'Enregistrer' : 'Valider la vente' }}</span>
            </button>
          </div>
        </div>
      </template>
    </BaseModal>

    <!-- MODAL: Détails & Guides -->
    <BaseModal
      v-model="showDetailModal"
      size="lg"
    >
      <template #header>
        <div class="sale-modal-header-left">
          <div class="modal-icon-well" aria-hidden="true">
            <FileText :size="18" />
          </div>
          <div class="sale-modal-heading">
            <h3 class="sale-modal-title">Vente #{{ selectedSale?.id }}</h3>
            <p class="sale-modal-subtitle tabular-nums">
              {{ formatDateTime(selectedSale?.date) }}
            </p>
          </div>
        </div>
        <div class="detail-header-actions">
          <button
            v-if="selectedSale && canEditSale(selectedSale)"
            type="button"
            class="btn btn-secondary btn-xs"
            @click="openEditSaleModal(selectedSale)"
          >
            <Pencil :size="13" />
            <span>Modifier</span>
          </button>
          <button
            type="button"
            class="modal-close-btn"
            aria-label="Fermer"
            title="Fermer"
            @click="showDetailModal = false"
          >
            <X :size="16" />
          </button>
        </div>
      </template>

      <div v-if="selectedSale" class="detail-content">
        <!-- Meta Banner: 4 cols in SOLO_MODE, 5 cols otherwise -->
        <div class="detail-meta-grid" :class="{ 'is-multi-user': !SOLO_MODE }">
          <div class="meta-cell">
            <span class="meta-label">Client</span>
            <div class="meta-value">{{ selectedSale.client?.nom || '-' }}</div>
            <div class="meta-sub">{{ selectedSale.client?.numero || 'Sans numéro' }}</div>
          </div>

          <div v-if="!SOLO_MODE" class="meta-cell">
            <span class="meta-label">Vendeur</span>
            <div class="meta-value">{{ selectedSale.user_affilie?.prenom }} {{ selectedSale.user_affilie?.nom }}</div>
            <div class="meta-sub">{{ selectedSale.user_affilie?.email || '' }}</div>
          </div>

          <div class="meta-cell">
            <span class="meta-label">Règlement</span>
            <div class="mt-1">
              <span class="badge badge-primary">{{ selectedSale.methode_paiement?.label || '-' }}</span>
            </div>
          </div>

          <div class="meta-cell">
            <span class="meta-label">Fournisseur & Achat</span>
            <div
              v-if="getSaleSuppliersSummary(selectedSale).length || getSaleOrderNumbersSummary(selectedSale).length"
              class="meta-suppliers-list"
            >
              <div v-if="getSaleSuppliersSummary(selectedSale).length" class="flex-wrap-gap">
                <span
                  v-for="supName in getSaleSuppliersSummary(selectedSale)"
                  :key="supName"
                  class="badge badge-neutral"
                >
                  {{ supName }}
                </span>
              </div>
              <div v-if="getSaleOrderNumbersSummary(selectedSale).length" class="flex-wrap-gap">
                <span
                  v-for="orderNum in getSaleOrderNumbersSummary(selectedSale)"
                  :key="orderNum"
                  class="order-copy-chip font-mono"
                >
                  <span>#{{ orderNum }}</span>
                  <button
                    type="button"
                    class="btn-copy-inline"
                    title="Copier le numéro de commande"
                    @click="copyText(orderNum, 'N° commande copié.')"
                  >
                    <Copy :size="11" />
                  </button>
                </span>
              </div>
            </div>
            <div v-else class="meta-sub italic">
              Non renseigné
              <button
                v-if="canEditSale(selectedSale)"
                type="button"
                class="meta-add-btn"
                @click="openEditSaleModal(selectedSale)"
              >
                Ajouter
              </button>
            </div>
          </div>

          <div class="meta-cell meta-cell-total">
            <span class="meta-label">Total réglé</span>
            <div class="meta-total money text-emerald">{{ formatAriary(selectedSale.total) }}</div>
          </div>
        </div>

        <!-- Ordered Items -->
        <div class="detail-section-title">Articles de la commande</div>
        <div class="detail-items-list">
          <div v-for="cmd in selectedSale.commandes" :key="cmd.id" class="detail-item-card">
            <div class="detail-item-top">
              <div class="detail-prod-info">
                <div v-if="cmd.produit_image" class="detail-prod-thumb">
                  <img :src="resolveImageUrl(cmd.produit_image)" :alt="cmd.produit_nom" class="detail-prod-img" />
                </div>
                <div v-else class="detail-prod-fallback" aria-hidden="true">
                  <Package :size="16" />
                </div>
                <div class="detail-prod-text">
                  <div class="font-semibold">{{ cmd.produit_nom || cmd.produit?.nom }}</div>
                  <p v-if="cmd.produit?.description" class="text-xs text-muted">{{ cmd.produit.description }}</p>
                  <div v-if="cmd.fournisseur || cmd.numero_commande_fournisseur" class="detail-item-badges">
                    <span v-if="cmd.fournisseur" class="badge badge-neutral">
                      <Truck :size="10" />
                      <span>{{ cmd.fournisseur.nom }}</span>
                      <a
                        v-if="safeHttpUrl(cmd.fournisseur.site_web)"
                        :href="safeHttpUrl(cmd.fournisseur.site_web)"
                        target="_blank"
                        rel="noopener noreferrer"
                        class="supplier-ext-link"
                        title="Ouvrir le site du fournisseur"
                        @click.stop
                      >
                        <ExternalLink :size="10" />
                      </a>
                    </span>
                    <span v-if="cmd.numero_commande_fournisseur" class="order-copy-chip font-mono">
                      <Tag :size="10" />
                      <span>#{{ cmd.numero_commande_fournisseur }}</span>
                      <button
                        type="button"
                        class="btn-copy-inline"
                        title="Copier le numéro de commande"
                        @click="copyText(cmd.numero_commande_fournisseur, 'N° commande fournisseur copié.')"
                      >
                        <Copy :size="10" />
                      </button>
                    </span>
                  </div>
                </div>
              </div>

              <div class="detail-item-pricing">
                <span class="text-xs text-muted money">{{ cmd.quantite }} × {{ formatAriary(cmd.prix_unitaire) }}</span>
                <template v-if="Number(cmd.remise_montant || 0) > 0">
                  <span class="detail-line-gross money">
                    {{ formatAriary(cmd.sous_total_brut ?? ((cmd.quantite || 0) * (cmd.prix_unitaire || 0))) }}
                  </span>
                  <span class="detail-line-disc-pill money">
                    −{{ formatAriary(cmd.remise_montant) }}
                    <template v-if="cmd.remise_type === 'percent'">
                      ({{ Number(cmd.remise_valeur || 0) }}%)
                    </template>
                  </span>
                  <strong class="money text-emerald">{{ formatAriary(cmd.sous_total ?? 0) }}</strong>
                </template>
                <strong v-else class="money text-emerald">
                  {{ formatAriary(cmd.sous_total ?? ((cmd.quantite || 0) * (cmd.prix_unitaire || 0))) }}
                </strong>
              </div>
            </div>

            <!-- Activation Guides -->
            <div v-if="cmd.produit?.activations?.length" class="detail-guides-wrap">
              <div v-for="act in cmd.produit.activations" :key="act.id" class="guide-box">
                <div class="guide-box-header">
                  <span class="guide-box-label">Guide d'activation</span>
                  <button
                    type="button"
                    class="btn btn-secondary btn-xs"
                    @click="copyText(act.guide, 'Guide d\'activation copié.')"
                  >
                    <Copy :size="12" />
                    <span>Copier le guide</span>
                  </button>
                </div>
                <pre class="guide-pre">{{ act.guide }}</pre>
              </div>
            </div>
          </div>
        </div>

        <!-- Totals Breakdown (when any discount is applied) -->
        <div v-if="hasDetailDiscounts(selectedSale)" class="detail-totals-card">
          <div class="detail-total-row">
            <span>Sous-total brut</span>
            <span class="money">{{ formatAriary(getDetailGrossTotal(selectedSale)) }}</span>
          </div>
          <div v-if="getDetailLineDiscountsTotal(selectedSale) > 0" class="detail-total-row is-discount">
            <span>Remises lignes</span>
            <span class="money">−{{ formatAriary(getDetailLineDiscountsTotal(selectedSale)) }}</span>
          </div>
          <div v-if="Number(selectedSale.remise_montant || 0) > 0" class="detail-total-row is-discount">
            <span>
              Remise commande
              <template v-if="selectedSale.remise_type === 'percent'">
                ({{ Number(selectedSale.remise_valeur || 0) }}%)
              </template>
              <span v-if="selectedSale.remise_motif" class="detail-motif-tag">
                — {{ selectedSale.remise_motif }}
              </span>
            </span>
            <span class="money">−{{ formatAriary(selectedSale.remise_montant) }}</span>
          </div>
          <div class="detail-total-row is-final">
            <span>Total Net Réglé</span>
            <span class="money text-emerald">{{ formatAriary(selectedSale.total) }}</span>
          </div>
        </div>
      </div>

      <template #footer>
        <button type="button" class="btn btn-secondary" @click="showDetailModal = false">
          Fermer
        </button>
      </template>
    </BaseModal>

    <!-- MODAL: Création Rapide Client -->
    <BaseModal
      v-model="showQuickClientModal"
      title="Nouveau client"
      subtitle="Créez un client rapidement pour l'associer à cette vente."
      size="sm"
      :persistent="quickClientSaving"
    >
      <form id="quick-client-form" class="quick-form" @submit.prevent="createQuickClient">
        <div class="form-group">
          <label for="quick-client-nom" class="form-label">Nom complet / Entreprise *</label>
          <input
            id="quick-client-nom"
            v-model="quickClientForm.nom"
            name="nom"
            type="text"
            required
            class="form-input"
            placeholder="Ex: Rakoto Jean"
          />
        </div>
        <div class="form-group">
          <label for="quick-client-numero" class="form-label">Téléphone / WhatsApp</label>
          <input
            id="quick-client-numero"
            v-model="quickClientForm.numero"
            name="numero"
            type="text"
            class="form-input"
            placeholder="Ex: 034 12 345 67"
          />
        </div>
        <div class="form-group mb-0">
          <label for="quick-client-provenance" class="form-label">Provenance</label>
          <select
            id="quick-client-provenance"
            v-model="quickClientForm.provenance_id"
            name="provenance_id"
            class="form-select"
          >
            <option :value="null">Aucune / Direct</option>
            <option v-for="p in provenancesList" :key="p.id" :value="p.id">{{ p.label }}</option>
          </select>
        </div>
      </form>

      <template #footer>
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="quickClientSaving"
          @click="showQuickClientModal = false"
        >
          Annuler
        </button>
        <button
          type="submit"
          form="quick-client-form"
          class="btn btn-primary"
          :disabled="quickClientSaving || !quickClientForm.nom.trim()"
        >
          {{ quickClientSaving ? 'Création...' : 'Créer et sélectionner' }}
        </button>
      </template>
    </BaseModal>

    <!-- MODAL: Création Rapide Fournisseur -->
    <BaseModal
      v-model="showQuickSupplierModal"
      title="Nouveau fournisseur"
      subtitle="Ajoutez un partenaire d'approvisionnement en quelques secondes."
      size="sm"
      :persistent="quickSupplierSaving"
    >
      <form id="quick-supplier-form" class="quick-form" @submit.prevent="createQuickSupplier">
        <div class="form-group">
          <label for="quick-supplier-nom" class="form-label">Nom du fournisseur *</label>
          <input
            id="quick-supplier-nom"
            v-model="quickSupplierForm.nom"
            name="nom"
            type="text"
            required
            class="form-input"
            placeholder="Ex: Kinguin, G2A, Eneba..."
          />
        </div>
        <div class="form-group">
          <label for="quick-supplier-site" class="form-label">Site web / Lien d'achat</label>
          <input
            id="quick-supplier-site"
            v-model="quickSupplierForm.site_web"
            name="site_web"
            type="text"
            class="form-input"
            placeholder="Ex: https://www.kinguin.net"
          />
        </div>
        <div class="form-group mb-0">
          <label for="quick-supplier-contact" class="form-label">Contact / Support</label>
          <input
            id="quick-supplier-contact"
            v-model="quickSupplierForm.contact"
            name="contact"
            type="text"
            class="form-input"
            placeholder="Ex: WhatsApp ou email support"
          />
        </div>
      </form>

      <template #footer>
        <button
          type="button"
          class="btn btn-secondary"
          :disabled="quickSupplierSaving"
          @click="showQuickSupplierModal = false"
        >
          Annuler
        </button>
        <button
          type="submit"
          form="quick-supplier-form"
          class="btn btn-primary"
          :disabled="quickSupplierSaving || !quickSupplierForm.nom.trim()"
        >
          {{ quickSupplierSaving ? 'Création...' : 'Créer et sélectionner' }}
        </button>
      </template>
    </BaseModal>

    <!-- Confirm Dialog: Delete Sale -->
    <ConfirmDialog
      v-model="showDeleteConfirm"
      title="Supprimer cette vente"
      :message="saleToDelete ? `Voulez-vous vraiment supprimer la vente #${saleToDelete.id} (${formatAriary(saleToDelete.total)}) ? Cette action est irréversible.` : ''"
      confirm-text="Supprimer"
      cancel-text="Annuler"
      variant="danger"
      :loading="deletingSale"
      @confirm="confirmDeleteSale"
      @cancel="saleToDelete = null"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import {
  Plus,
  Search,
  FileText,
  Pencil,
  Trash2,
  X,
  Check,
  Copy,
  Users,
  Zap,
  RotateCcw,
  Lock,
  Package,
  ExternalLink,
  ShoppingCart,
  Clock,
  Globe,
  CreditCard,
  User,
  Calendar,
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  ArrowDownToLine,
  SlidersHorizontal,
  ChevronDown,
  Tag,
  Truck,
  Percent,
  AlertTriangle,
  TrendingUp,
  TrendingDown
} from '@lucide/vue'
import confetti from 'canvas-confetti'
import apiClient from '../api/client'
import { SOLO_MODE } from '../config'
import { formatAriary, safeHttpUrl } from '../utils/formatters'
import { useToast } from '../composables/useToast'
import { useAuth } from '../composables/useAuth'
import { resolveImageUrl } from '../utils/imageHelper'
import { getProvenanceStyle } from '../utils/provenanceHelper'
import BaseModal from '../components/BaseModal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import PaginationBar from '../components/PaginationBar.vue'
import MultiSelectDropdown from '../components/MultiSelectDropdown.vue'
import SearchableSelect from '../components/SearchableSelect.vue'

const route = useRoute()
const { user, isSuperAdmin } = useAuth()
const toast = useToast()

const sales = ref([])
const clientsList = ref([])
const productsList = ref([])
const paymentMethods = ref([])
const vendorsList = ref([])
const provenancesList = ref([])
const suppliersList = ref([])
const loading = ref(false)
const submitting = ref(false)

// Pagination
const currentPage = ref(1)
const pageSize = ref(25)

// Filters Drawer State
const showAdvancedFilters = ref(false)

// Quick Create Modals
const showQuickClientModal = ref(false)
const quickClientForm = ref({ nom: '', numero: '', provenance_id: null })
const quickClientSaving = ref(false)

const showQuickSupplierModal = ref(false)
const quickSupplierForm = ref({ nom: '', site_web: '', contact: '' })
const quickSupplierSaving = ref(false)

// Delete Confirm Dialog
const showDeleteConfirm = ref(false)
const saleToDelete = ref(null)
const deletingSale = ref(false)

// Filter & Sort State
const filters = ref({
  vendeur: '',
  search: '',
  date_debut: '',
  date_fin: '',
  methodes_paiement: [],
  client: '',
  fournisseur: '',
  provenances: [],
  montant_min: '',
  montant_max: ''
})

const currentSort = ref({
  field: 'date',
  direction: 'desc'
})
const sortSelectValue = ref('date-desc')
const activePeriodPreset = ref('all')
let searchTimeout = null

// Modals State
const showCreateModal = ref(false)
const showDetailModal = ref(false)
const selectedSale = ref(null)
const isEditing = ref(false)
const editingSaleId = ref(null)

function getLocalDateTimeString(date = new Date()) {
  const pad = (n) => String(n).padStart(2, '0')
  const year = date.getFullYear()
  const month = pad(date.getMonth() + 1)
  const day = pad(date.getDate())
  const hours = pad(date.getHours())
  const minutes = pad(date.getMinutes())
  return `${year}-${month}-${day}T${hours}:${minutes}`
}

const DISCOUNT_TYPE_OPTIONS = [
  { value: 'none', label: 'Aucune' },
  { value: 'percent', label: '%' },
  { value: 'manual_total', label: 'Total final (Ar)' },
  { value: 'fixed', label: 'Montant (Ar)' }
]

function createEmptyArticleLine() {
  return {
    produit_id: '',
    quantite: 1,
    prix_unitaire: 0,
    prix_achat: null,
    fournisseur_id: null,
    numero_commande_fournisseur: '',
    showSupplier: false,
    remise_type: 'none',
    remise_valeur: 0,
    showDiscount: false
  }
}

const form = ref({
  client_id: '',
  date: getLocalDateTimeString(),
  user_affilie_id: '',
  methode_paiement_id: '',
  fournisseur_id: '',
  numero_commande_fournisseur: '',
  remise_type: 'none',
  remise_valeur: 0,
  remise_motif: '',
  articles: [createEmptyArticleLine()]
})

// Dropdown Option Lists (Emoji-free)
const clientOptions = computed(() => {
  return (clientsList.value || []).map((c) => ({
    id: c.id,
    label: c.nom,
    subtitle: c.numero ? c.numero : (c.email || 'Sans contact')
  }))
})

const supplierOptions = computed(() => {
  return (suppliersList.value || [])
    .filter((s) => s.is_active !== false)
    .map((s) => ({
      id: s.id,
      label: s.nom,
      subtitle: s.contact || (s.site_web ? cleanUrlDisplay(s.site_web) : '')
    }))
})

const productOptions = computed(() => {
  return (productsList.value || []).map((p) => ({
    id: p.id,
    label: p.nom,
    subtitle: p.prix_actif ? formatAriary(p.prix_actif) : (p.prix_achat ? `Coût : ${formatAriary(p.prix_achat)}` : '')
  }))
})

const vendorOptions = computed(() => {
  const list = []
  if (user.value) {
    list.push({
      id: user.value.id,
      label: `Moi-même (${user.value.prenom || ''} ${user.value.nom || ''})`.trim(),
      subtitle: user.value.role?.label || 'Utilisateur connecté'
    })
  }
  for (const u of vendorsList.value || []) {
    if (user.value && u.id === user.value.id) continue
    list.push({
      id: u.id,
      label: `${u.prenom || ''} ${u.nom || ''}`.trim(),
      subtitle: u.role?.label || 'Vendeur'
    })
  }
  return list
})

const provenanceOptions = computed(() => {
  return provenancesList.value.map((p) => {
    const st = getProvenanceStyle(p.label)
    return {
      id: p.id,
      label: p.label,
      count: p.clients_count,
      color: { dot: st.dot, text: st.text, bg: st.bg }
    }
  })
})

const paymentMethodOptions = computed(() => {
  return paymentMethods.value.map((m) => {
    let sub = ''
    if (m.details) {
      const firstLine = m.details.split('\n')[0].trim()
      sub = firstLine.length > 32 ? firstLine.slice(0, 30) + '...' : firstLine
    }
    return {
      id: m.id,
      label: m.label,
      subtitle: sub,
      color: { dot: '#10B981', text: '#34D399' }
    }
  })
})

// Discount Calculation Helpers
function getLineGross(line) {
  return Math.max(0, (Number(line.quantite) || 0) * (Number(line.prix_unitaire) || 0))
}

function computeDiscountAmount(gross, type, value) {
  if (gross <= 0 || !type || type === 'none') return 0
  const val = Number(value)
  if (!Number.isFinite(val) || val < 0) return 0
  if (type === 'percent') {
    if (val > 100) return Math.round(gross)
    return Math.round((gross * val) / 100)
  }
  if (type === 'manual_total') {
    if (val > gross) return 0
    return Math.max(0, Math.round(gross - val))
  }
  if (type === 'fixed') {
    return Math.round(Math.min(val, gross))
  }
  return 0
}

function getLineDiscountAmount(line) {
  return computeDiscountAmount(getLineGross(line), line.remise_type, line.remise_valeur)
}

function getLineNet(line) {
  return Math.max(0, getLineGross(line) - getLineDiscountAmount(line))
}

function getLineDiscountError(line) {
  if (!line.remise_type || line.remise_type === 'none') return ''
  const val = Number(line.remise_valeur)
  if (line.remise_valeur === '' || line.remise_valeur === null || line.remise_valeur === undefined) return ''
  if (!Number.isFinite(val) || val < 0) return 'Valeur négative interdite.'
  const gross = getLineGross(line)
  if (line.remise_type === 'percent' && val > 100) return 'Max 100%.'
  if (line.remise_type === 'manual_total' && val > gross) return `Max ${formatAriary(gross)}.`
  if (line.remise_type === 'fixed' && val > gross) return `Max ${formatAriary(gross)}.`
  return ''
}

function onLineDiscountTypeChange(line, newType) {
  line.remise_type = newType
  if (newType === 'none') {
    line.remise_valeur = 0
  } else if (newType === 'manual_total') {
    line.remise_valeur = getLineGross(line)
  } else {
    line.remise_valeur = 0
  }
}

function setOrderDiscountType(newType) {
  form.value.remise_type = newType
  if (newType === 'none') {
    form.value.remise_valeur = 0
    form.value.remise_motif = ''
  } else if (newType === 'manual_total') {
    form.value.remise_valeur = computedSubtotal.value
  } else {
    form.value.remise_valeur = 0
  }
}

const orderDiscountValueLabel = computed(() => {
  switch (form.value.remise_type) {
    case 'percent': return 'Pourcentage (%)'
    case 'manual_total': return 'Total final souhaité (Ar)'
    case 'fixed': return 'Montant de la remise (Ar)'
    default: return 'Valeur'
  }
})

// Computed Totals & Active Filter Summaries
const computedGrossTotal = computed(() => {
  return form.value.articles.reduce((acc, line) => acc + getLineGross(line), 0)
})

const computedLineDiscountsTotal = computed(() => {
  return form.value.articles.reduce((acc, line) => acc + getLineDiscountAmount(line), 0)
})

const computedSubtotal = computed(() => {
  return Math.max(0, computedGrossTotal.value - computedLineDiscountsTotal.value)
})

const orderDiscountError = computed(() => {
  const type = form.value.remise_type
  if (!type || type === 'none') return ''
  const raw = form.value.remise_valeur
  if (raw === '' || raw === null || raw === undefined) return ''
  const val = Number(raw)
  if (!Number.isFinite(val) || val < 0) return 'La remise ne peut pas être négative.'
  if (type === 'percent' && val > 100) return 'Le pourcentage doit être compris entre 0 et 100%.'
  if (type === 'manual_total' && val > computedSubtotal.value) {
    return `Le total final ne peut pas dépasser le sous-total (${formatAriary(computedSubtotal.value)}).`
  }
  if (type === 'fixed' && val > computedSubtotal.value) {
    return `La remise ne peut pas dépasser le sous-total (${formatAriary(computedSubtotal.value)}).`
  }
  return ''
})

const computedOrderDiscountAmount = computed(() => {
  return computeDiscountAmount(computedSubtotal.value, form.value.remise_type, form.value.remise_valeur)
})

const computedTotalDiscounts = computed(() => {
  return computedLineDiscountsTotal.value + computedOrderDiscountAmount.value
})

const computedTotal = computed(() => {
  return Math.max(0, computedSubtotal.value - computedOrderDiscountAmount.value)
})

const hasDiscountValidationError = computed(() => {
  return Boolean(orderDiscountError.value) || form.value.articles.some((l) => Boolean(getLineDiscountError(l)))
})

// Live Margin Guardrail
const hasSelectedProducts = computed(() => {
  return form.value.articles.some((l) => Boolean(l.produit_id))
})

const computedTotalCost = computed(() => {
  return form.value.articles.reduce((acc, line) => {
    const qty = Number(line.quantite) || 0
    if (qty <= 0 || !line.produit_id) return acc
    if (line.prix_achat !== null && line.prix_achat !== undefined) {
      return acc + qty * Number(line.prix_achat)
    }
    const prod = productsList.value.find((item) => item.id === line.produit_id)
    return acc + qty * Number(prod?.prix_achat || 0)
  }, 0)
})

const computedEstimatedMargin = computed(() => {
  return computedTotal.value - computedTotalCost.value
})

const computedMarginRate = computed(() => {
  if (computedTotal.value <= 0) {
    return computedEstimatedMargin.value < 0 ? -100 : 0
  }
  return (computedEstimatedMargin.value / computedTotal.value) * 100
})

const marginBadgeState = computed(() => {
  if (computedEstimatedMargin.value < 0) return 'loss'
  if (computedMarginRate.value < 15) return 'low'
  return 'healthy'
})

const activeAdvancedFilterCount = computed(() => {
  let count = 0
  if (activePeriodPreset.value === 'custom' && (filters.value.date_debut || filters.value.date_fin)) count += 1
  if (filters.value.provenances?.length) count += filters.value.provenances.length
  if (filters.value.methodes_paiement?.length) count += filters.value.methodes_paiement.length
  if (filters.value.client) count += 1
  if (filters.value.fournisseur) count += 1
  if (filters.value.montant_min || filters.value.montant_max) count += 1
  return count
})

const hasActiveFilters = computed(() => {
  return !!(
    (!SOLO_MODE && filters.value.vendeur) ||
    filters.value.search ||
    filters.value.date_debut ||
    filters.value.date_fin ||
    filters.value.methodes_paiement?.length ||
    filters.value.client ||
    filters.value.fournisseur ||
    filters.value.provenances?.length ||
    filters.value.montant_min ||
    filters.value.montant_max ||
    activePeriodPreset.value !== 'all'
  )
})

const activeSupplierName = computed(() => {
  if (!filters.value.fournisseur) return ''
  const s = suppliersList.value.find((item) => String(item.id) === String(filters.value.fournisseur))
  return s ? s.nom : ''
})

const activeFilterVendorName = computed(() => {
  if (!filters.value.vendeur) return ''
  const v = vendorsList.value.find((u) => String(u.id) === String(filters.value.vendeur))
  return v ? `${v.prenom} ${v.nom}` : ''
})

const activeClientName = computed(() => {
  if (!filters.value.client) return ''
  const c = clientsList.value.find((item) => String(item.id) === String(filters.value.client))
  return c ? c.nom : ''
})

const activePeriodLabel = computed(() => {
  switch (activePeriodPreset.value) {
    case 'today': return "Aujourd'hui"
    case '7d': return '7 derniers jours'
    case 'month': return 'Ce mois'
    case 'custom': {
      const start = filters.value.date_debut || '...'
      const end = filters.value.date_fin || '...'
      return `${start} au ${end}`
    }
    default: return ''
  }
})

// Sorting & Pagination
const sortedSales = computed(() => {
  if (!Array.isArray(sales.value)) return []
  const list = [...sales.value]
  const { field, direction } = currentSort.value
  const factor = direction === 'asc' ? 1 : -1

  return list.sort((a, b) => {
    switch (field) {
      case 'id':
        return ((Number(a.id) || 0) - (Number(b.id) || 0)) * factor
      case 'date':
        return ((new Date(a.date).getTime() || 0) - (new Date(b.date).getTime() || 0)) * factor
      case 'total':
        return ((Number(a.total) || 0) - (Number(b.total) || 0)) * factor
      case 'client':
        return (a.client?.nom || '').localeCompare(b.client?.nom || '') * factor
      case 'vendeur': {
        const nameA = `${a.user_affilie?.prenom || ''} ${a.user_affilie?.nom || ''}`
        const nameB = `${b.user_affilie?.prenom || ''} ${b.user_affilie?.nom || ''}`
        return nameA.localeCompare(nameB) * factor
      }
      case 'reglement':
        return (a.methode_paiement?.label || '').localeCompare(b.methode_paiement?.label || '') * factor
      case 'provenance':
        return (a.client?.provenance?.label || '').localeCompare(b.client?.provenance?.label || '') * factor
      case 'articles':
        return ((a.commandes?.length || 0) - (b.commandes?.length || 0)) * factor
      default:
        return 0
    }
  })
})

const filteredSalesTotal = computed(() => {
  return sortedSales.value.reduce((acc, v) => acc + (Number(v.total) || 0), 0)
})

const paginatedSales = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  return sortedSales.value.slice(start, start + pageSize.value)
})

watch(
  () => sortedSales.value.length,
  (total) => {
    const maxPage = Math.max(1, Math.ceil(total / pageSize.value))
    if (currentPage.value > maxPage) {
      currentPage.value = maxPage
    }
  }
)

function canEditSale(vente) {
  if (!vente) return false
  return isSuperAdmin.value || (user.value?.id && (vente.user_affilie?.id === user.value.id || vente.user_affilie === user.value.id))
}

function toggleSort(field) {
  if (currentSort.value.field === field) {
    currentSort.value.direction = currentSort.value.direction === 'asc' ? 'desc' : 'asc'
  } else {
    currentSort.value.field = field
    currentSort.value.direction = (field === 'date' || field === 'total' || field === 'id' || field === 'articles') ? 'desc' : 'asc'
  }
  sortSelectValue.value = `${currentSort.value.field}-${currentSort.value.direction}`
  currentPage.value = 1
}

function onSortSelectChange() {
  const [field, direction] = sortSelectValue.value.split('-')
  currentSort.value = { field, direction }
  currentPage.value = 1
}

function onFilterChange() {
  currentPage.value = 1
  fetchSales()
}

function removeProvenanceFilter(id) {
  const idx = filters.value.provenances.indexOf(id)
  if (idx >= 0) {
    filters.value.provenances.splice(idx, 1)
    onFilterChange()
  }
}

function removePaymentFilter(id) {
  const idx = filters.value.methodes_paiement.indexOf(id)
  if (idx >= 0) {
    filters.value.methodes_paiement.splice(idx, 1)
    onFilterChange()
  }
}

function getProvenanceLabel(id) {
  const p = provenancesList.value.find((item) => String(item.id) === String(id))
  return p ? p.label : ''
}

function getPaymentMethodLabel(id) {
  const m = paymentMethods.value.find((item) => String(item.id) === String(id))
  return m ? m.label : ''
}

function formatAmountRange(min, max) {
  if (min && max) return `${formatAriary(min)} - ${formatAriary(max)}`
  if (min) return `≥ ${formatAriary(min)}`
  if (max) return `≤ ${formatAriary(max)}`
  return ''
}

// API Calls
async function fetchSales() {
  loading.value = true
  try {
    const params = {}
    if (!SOLO_MODE && filters.value.vendeur) params.vendeur = filters.value.vendeur
    if (filters.value.search) params.search = filters.value.search.trim()
    if (filters.value.date_debut) params.date_debut = filters.value.date_debut
    if (filters.value.date_fin) params.date_fin = filters.value.date_fin
    if (filters.value.client) params.client = filters.value.client
    if (filters.value.fournisseur) params.fournisseur = filters.value.fournisseur
    if (filters.value.montant_min) params.montant_min = filters.value.montant_min
    if (filters.value.montant_max) params.montant_max = filters.value.montant_max

    if (filters.value.provenances?.length) {
      params.provenances = filters.value.provenances.join(',')
    }
    if (filters.value.methodes_paiement?.length) {
      params.methodes_paiement = filters.value.methodes_paiement.join(',')
    }

    if (currentSort.value.field) {
      const backendMap = {
        date: 'date',
        total: 'total',
        id: 'id',
        client: 'client__nom',
        vendeur: 'user_affilie__nom',
        reglement: 'methode_paiement__label',
        provenance: 'client__provenance__label',
        fournisseur: 'fournisseur__nom'
      }
      const fieldName = backendMap[currentSort.value.field] || 'date'
      params.ordering = currentSort.value.direction === 'desc' ? `-${fieldName}` : fieldName
    }

    const res = await apiClient.get('/ventes/', { params })
    sales.value = res.data.results || res.data || []
  } catch (err) {
    console.error('Erreur chargement ventes:', err)
    toast.error('Impossible de charger les ventes.')
  } finally {
    loading.value = false
  }
}

async function fetchFormDependencies() {
  try {
    const [cRes, pRes, mRes, uRes, provRes, fournRes] = await Promise.all([
      apiClient.get('/clients/'),
      apiClient.get('/produits/'),
      apiClient.get('/ventes/methodes-paiement/'),
      SOLO_MODE ? Promise.resolve({ data: [] }) : apiClient.get('/auth/users/').catch(() => ({ data: [] })),
      apiClient.get('/clients/provenances/').catch(() => ({ data: [] })),
      apiClient.get('/ventes/fournisseurs/').catch(() => ({ data: [] }))
    ])
    clientsList.value = cRes.data.results || cRes.data || []
    productsList.value = pRes.data.results || pRes.data || []
    paymentMethods.value = mRes.data.results || mRes.data || []
    vendorsList.value = uRes.data.results || uRes.data || []
    provenancesList.value = provRes.data.results || provRes.data || []
    suppliersList.value = fournRes.data.results || fournRes.data || []
  } catch (err) {
    console.error('Erreur dépendances vente:', err)
    toast.error('Erreur lors du chargement des listes.')
  }
}

function toggleMySales() {
  if (!user.value?.id) return
  if (String(filters.value.vendeur) === String(user.value.id)) {
    filters.value.vendeur = ''
  } else {
    filters.value.vendeur = user.value.id
  }
  onFilterChange()
}

function onSearchInput() {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    currentPage.value = 1
    fetchSales()
  }, 300)
}

function clearSearch() {
  filters.value.search = ''
  onFilterChange()
}

const pad = (n) => String(n).padStart(2, '0')
const formatLocalDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

function setPeriodPreset(preset) {
  activePeriodPreset.value = preset
  const now = new Date()

  if (preset === 'today') {
    const ymd = formatLocalDate(now)
    filters.value.date_debut = ymd
    filters.value.date_fin = ymd
  } else if (preset === '7d') {
    const past = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 7)
    filters.value.date_debut = formatLocalDate(past)
    filters.value.date_fin = formatLocalDate(now)
  } else if (preset === 'month') {
    const firstDay = new Date(now.getFullYear(), now.getMonth(), 1)
    filters.value.date_debut = formatLocalDate(firstDay)
    filters.value.date_fin = formatLocalDate(now)
  } else {
    filters.value.date_debut = ''
    filters.value.date_fin = ''
  }
  onFilterChange()
}

function onCustomDateChange() {
  if (filters.value.date_debut && filters.value.date_fin && filters.value.date_debut > filters.value.date_fin) {
    const temp = filters.value.date_debut
    filters.value.date_debut = filters.value.date_fin
    filters.value.date_fin = temp
  }
  activePeriodPreset.value = (filters.value.date_debut || filters.value.date_fin) ? 'custom' : 'all'
  onFilterChange()
}

function resetFilters() {
  filters.value = {
    vendeur: '',
    search: '',
    date_debut: '',
    date_fin: '',
    methodes_paiement: [],
    client: '',
    fournisseur: '',
    provenances: [],
    montant_min: '',
    montant_max: ''
  }
  activePeriodPreset.value = 'all'
  currentSort.value = { field: 'date', direction: 'desc' }
  sortSelectValue.value = 'date-desc'
  currentPage.value = 1
  fetchSales()
}

// Form Helpers (NO auto-preselect of first client or product)
function resetForm() {
  form.value = {
    client_id: '',
    date: getLocalDateTimeString(),
    user_affilie_id: user.value?.id || '',
    methode_paiement_id: '',
    fournisseur_id: '',
    numero_commande_fournisseur: '',
    remise_type: 'none',
    remise_valeur: 0,
    remise_motif: '',
    articles: [createEmptyArticleLine()]
  }
}

function getActivePrice(productId) {
  if (!productId) return null
  const p = productsList.value.find((item) => item.id === productId)
  return p?.prix_actif ?? null
}

function resetToActivePrice(line) {
  const price = getActivePrice(line.produit_id)
  if (price !== null && price !== undefined) {
    line.prix_unitaire = Number(price)
  }
}

async function openCreateSaleModal() {
  if (!isSuperAdmin.value) {
    toast.warning("Permission refusée. Seul un administrateur peut enregistrer de nouvelles ventes.")
    return
  }
  isEditing.value = false
  editingSaleId.value = null

  if (!productsList.value.length || !clientsList.value.length) {
    await fetchFormDependencies()
  }

  resetForm()
  showCreateModal.value = true
}

function openEditSaleModal(vente) {
  if (!canEditSale(vente)) {
    toast.warning("Permission refusée. Vous ne pouvez pas modifier cette vente.")
    return
  }
  isEditing.value = true
  editingSaleId.value = vente.id
  showDetailModal.value = false

  form.value = {
    client_id: vente.client?.id || '',
    date: vente.date ? getLocalDateTimeString(new Date(vente.date)) : getLocalDateTimeString(),
    user_affilie_id: vente.user_affilie?.id || (user.value?.id || ''),
    methode_paiement_id: vente.methode_paiement?.id || '',
    fournisseur_id: vente.fournisseur?.id || '',
    numero_commande_fournisseur: vente.numero_commande_fournisseur || '',
    remise_type: vente.remise_type || 'none',
    remise_valeur: Number(vente.remise_valeur || 0),
    remise_motif: vente.remise_motif || '',
    articles: vente.commandes?.length
      ? vente.commandes.map((cmd) => {
          const lineSupplierId = cmd.fournisseur?.id || cmd.fournisseur_id || null
          const lineOrderNum = cmd.numero_commande_fournisseur || cmd.numero_commande || ''
          const lineRemiseType = cmd.remise_type || 'none'
          const lineRemiseVal = Number(cmd.remise_valeur || 0)
          return {
            produit_id: cmd.produit?.id || cmd.produit || '',
            quantite: cmd.quantite || 1,
            prix_unitaire: Number(cmd.prix_unitaire || 0),
            prix_achat: cmd.prix_achat !== undefined && cmd.prix_achat !== null ? Number(cmd.prix_achat) : null,
            fournisseur_id: lineSupplierId,
            numero_commande_fournisseur: lineOrderNum,
            showSupplier: Boolean(lineSupplierId || lineOrderNum),
            remise_type: lineRemiseType,
            remise_valeur: lineRemiseVal,
            showDiscount: lineRemiseType !== 'none'
          }
        })
      : [createEmptyArticleLine()]
  }
  showCreateModal.value = true
}

function addArticleLine() {
  const newLine = createEmptyArticleLine()
  if (form.value.fournisseur_id) {
    newLine.fournisseur_id = Number(form.value.fournisseur_id)
  }
  if (form.value.numero_commande_fournisseur) {
    newLine.numero_commande_fournisseur = form.value.numero_commande_fournisseur
  }
  form.value.articles.push(newLine)
}

function applyGlobalSupplierToAll() {
  if (!form.value.fournisseur_id && !form.value.numero_commande_fournisseur) return
  form.value.articles.forEach((art) => {
    if (form.value.fournisseur_id) art.fournisseur_id = Number(form.value.fournisseur_id)
    if (form.value.numero_commande_fournisseur) art.numero_commande_fournisseur = form.value.numero_commande_fournisseur
    art.showSupplier = true
  })
  toast.info('Fournisseur global appliqué aux lignes.')
}

function onGlobalSupplierChange() {
  if (form.value.fournisseur_id) {
    form.value.articles.forEach((art) => {
      if (!art.fournisseur_id) {
        art.fournisseur_id = Number(form.value.fournisseur_id)
      }
    })
  }
}

function removeArticleLine(idx) {
  form.value.articles.splice(idx, 1)
}

function onProductSelect(line) {
  const p = productsList.value.find((item) => item.id === line.produit_id)
  if (p) {
    line.prix_unitaire = Number(p.prix_actif ?? 0)
    line.prix_achat = Number(p.prix_achat ?? 0)
  } else {
    line.prix_achat = null
  }
}

function extractErrorMessage(err) {
  if (!err) return "Une erreur est survenue lors de l'enregistrement de la vente."
  if (err.response?.data) {
    const data = err.response.data
    if (typeof data === 'string') return data
    if (data.error) return data.error
    if (data.detail) return data.detail
    if (Array.isArray(data.non_field_errors) && data.non_field_errors.length) {
      return data.non_field_errors.join(' ')
    }
    const errors = []
    for (const [key, value] of Object.entries(data)) {
      if (Array.isArray(value)) {
        errors.push(`${key}: ${value.join(', ')}`)
      } else if (typeof value === 'object' && value !== null) {
        errors.push(`${key}: ${JSON.stringify(value)}`)
      } else {
        errors.push(`${key}: ${value}`)
      }
    }
    if (errors.length) return errors.join(' | ')
  }
  return err.message || 'Erreur lors de la validation de la vente.'
}

async function submitCreateSale() {
  if (!form.value.client_id) {
    toast.warning('Veuillez sélectionner un client.')
    return
  }
  if (!form.value.methode_paiement_id) {
    toast.warning('Veuillez sélectionner un mode de règlement.')
    return
  }
  if (form.value.articles.some((a) => !a.produit_id)) {
    toast.warning('Veuillez sélectionner un produit sur chaque ligne.')
    return
  }
  if (hasDiscountValidationError.value) {
    toast.warning(orderDiscountError.value || 'Veuillez corriger les remises invalides.')
    return
  }

  submitting.value = true
  try {
    const payload = {
      client_id: form.value.client_id,
      user_affilie_id: SOLO_MODE
        ? (form.value.user_affilie_id || user.value?.id || undefined)
        : (form.value.user_affilie_id || undefined),
      methode_paiement_id: form.value.methode_paiement_id,
      fournisseur_id: form.value.fournisseur_id ? Number(form.value.fournisseur_id) : null,
      date: form.value.date ? new Date(form.value.date).toISOString() : undefined,
      numero_commande_fournisseur: form.value.numero_commande_fournisseur ? form.value.numero_commande_fournisseur.trim() : null,
      remise_type: form.value.remise_type || 'none',
      remise_valeur: form.value.remise_type !== 'none' ? Number(form.value.remise_valeur || 0) : 0,
      remise_motif: form.value.remise_motif ? form.value.remise_motif.trim() : '',
      // Explicitly strip UI-only showSupplier, showDiscount and prix_achat flags
      articles: form.value.articles.map((a) => ({
        produit_id: a.produit_id,
        quantite: a.quantite,
        prix_unitaire: a.prix_unitaire,
        fournisseur_id: a.fournisseur_id ? Number(a.fournisseur_id) : null,
        numero_commande_fournisseur: a.numero_commande_fournisseur ? a.numero_commande_fournisseur.trim() : null,
        remise_type: a.remise_type || 'none',
        remise_valeur: a.remise_type && a.remise_type !== 'none' ? Number(a.remise_valeur || 0) : 0
      }))
    }

    if (isEditing.value && editingSaleId.value) {
      await apiClient.put(`/ventes/${editingSaleId.value}/`, payload)
      toast.success(`Vente #${editingSaleId.value} mise à jour.`)
    } else {
      await apiClient.post('/ventes/', payload)
      toast.success('Vente enregistrée avec succès.')
      confetti({
        particleCount: 80,
        spread: 65,
        origin: { y: 0.65 }
      })
    }

    showCreateModal.value = false
    await fetchSales()
  } catch (err) {
    console.error('Erreur validation vente:', err)
    toast.error(extractErrorMessage(err))
  } finally {
    submitting.value = false
  }
}

function openDetailModal(vente) {
  selectedSale.value = vente
  showDetailModal.value = true
}

function requestDeleteSale(vente) {
  saleToDelete.value = vente
  showDeleteConfirm.value = true
}

async function confirmDeleteSale() {
  if (!saleToDelete.value) return
  deletingSale.value = true
  try {
    const id = saleToDelete.value.id
    await apiClient.delete(`/ventes/${id}/`)
    showDeleteConfirm.value = false
    saleToDelete.value = null
    toast.success(`Vente #${id} supprimée.`)
    await fetchSales()
  } catch (err) {
    console.error('Erreur suppression vente:', err)
    toast.error('Impossible de supprimer la vente.')
  } finally {
    deletingSale.value = false
  }
}

async function copyText(txt, msg = 'Copié dans le presse-papier.') {
  if (!txt) return
  try {
    await navigator.clipboard.writeText(txt)
    toast.success(msg)
  } catch {
    toast.error('Impossible de copier dans le presse-papier.')
  }
}

// Formatting Helpers
function formatShortDate(dateStr) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: 'short',
    year: '2-digit'
  })
}

function formatShortTime(dateStr) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleTimeString('fr-FR', {
    hour: '2-digit',
    minute: '2-digit'
  })
}

function formatDateTime(dateStr) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('fr-FR', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

function getFirstArticleName(vente) {
  const first = vente?.commandes?.[0]
  if (!first) return 'Aucun article'
  return first.produit_nom || first.produit?.nom || 'Article'
}

function getExtraArticlesCount(vente) {
  const len = vente?.commandes?.length || 0
  return len > 1 ? len - 1 : 0
}

function getArticlesTooltip(vente) {
  if (!vente?.commandes?.length) return 'Aucun article'
  return vente.commandes
    .map((c) => `${c.quantite || 1}x ${c.produit_nom || c.produit?.nom || 'Article'}`)
    .join(', ')
}

function getSaleSuppliersSummary(vente) {
  if (!vente) return []
  const suppliers = []
  if (vente.fournisseur?.nom) {
    suppliers.push(vente.fournisseur.nom)
  }
  if (Array.isArray(vente.commandes)) {
    for (const cmd of vente.commandes) {
      if (cmd.fournisseur?.nom && !suppliers.includes(cmd.fournisseur.nom)) {
        suppliers.push(cmd.fournisseur.nom)
      }
    }
  }
  return suppliers
}

function getSaleOrderNumbersSummary(vente) {
  if (!vente) return []
  const orders = []
  if (vente.numero_commande_fournisseur) {
    orders.push(vente.numero_commande_fournisseur)
  }
  if (Array.isArray(vente.commandes)) {
    for (const cmd of vente.commandes) {
      const num = cmd.numero_commande_fournisseur || cmd.numero_commande
      if (num && !orders.includes(num)) {
        orders.push(num)
      }
    }
  }
  return orders
}

function getCompactSupplierLabel(vente) {
  const sups = getSaleSuppliersSummary(vente)
  const orders = getSaleOrderNumbersSummary(vente)
  if (sups.length) return sups[0]
  if (orders.length) return `#${orders[0]}`
  return ''
}

function getSupplierBadgeTitle(vente) {
  const parts = []
  const sups = getSaleSuppliersSummary(vente)
  const cmds = getSaleOrderNumbersSummary(vente)
  if (sups.length) parts.push(`Fournisseur(s): ${sups.join(', ')}`)
  if (cmds.length) parts.push(`N° Cmd: ${cmds.join(', ')}`)
  return parts.join(' | ') || 'Fournisseur'
}

function getDetailLineDiscountsTotal(vente) {
  if (!vente?.commandes?.length) return 0
  return vente.commandes.reduce((acc, cmd) => acc + (Number(cmd.remise_montant) || 0), 0)
}

function getDetailGrossTotal(vente) {
  if (vente?.sous_total_brut !== undefined && vente?.sous_total_brut !== null) {
    return Number(vente.sous_total_brut) || 0
  }
  if (!vente?.commandes?.length) return Number(vente?.total) || 0
  return vente.commandes.reduce(
    (acc, cmd) => acc + Number(cmd.sous_total_brut ?? ((cmd.quantite || 0) * (cmd.prix_unitaire || 0))),
    0
  )
}

function hasDetailDiscounts(vente) {
  if (!vente) return false
  return (
    Number(vente.total_remises || 0) > 0 ||
    Number(vente.remise_montant || 0) > 0 ||
    getDetailLineDiscountsTotal(vente) > 0
  )
}

function cleanUrlDisplay(url) {
  if (!url) return ''
  return url.replace(/^https?:\/\/(www\.)?/i, '').replace(/\/$/, '')
}

// Quick Client Modal
function openQuickClientModal() {
  quickClientForm.value = { nom: '', numero: '', provenance_id: null }
  showQuickClientModal.value = true
}

async function createQuickClient() {
  if (!quickClientForm.value.nom.trim()) return
  quickClientSaving.value = true
  try {
    const payload = {
      nom: quickClientForm.value.nom.trim(),
      numero: quickClientForm.value.numero.trim() || null,
      provenance_id: quickClientForm.value.provenance_id || null
    }
    const res = await apiClient.post('/clients/', payload)
    clientsList.value.unshift(res.data)
    form.value.client_id = res.data.id
    showQuickClientModal.value = false
    toast.success(`Client « ${res.data.nom} » créé et sélectionné.`)
  } catch (err) {
    console.error('Erreur création rapide client:', err)
    toast.error(err.response?.data?.nom?.[0] || err.response?.data?.detail || 'Erreur lors de la création du client.')
  } finally {
    quickClientSaving.value = false
  }
}

// Quick Supplier Modal
function openQuickSupplierModal() {
  quickSupplierForm.value = { nom: '', site_web: '', contact: '' }
  showQuickSupplierModal.value = true
}

async function createQuickSupplier() {
  if (!quickSupplierForm.value.nom.trim()) return
  quickSupplierSaving.value = true
  try {
    const payload = {
      nom: quickSupplierForm.value.nom.trim(),
      site_web: quickSupplierForm.value.site_web.trim() || undefined,
      contact: quickSupplierForm.value.contact.trim() || undefined,
      is_active: true
    }
    const res = await apiClient.post('/ventes/fournisseurs/', payload)
    suppliersList.value.push(res.data)
    form.value.fournisseur_id = res.data.id
    showQuickSupplierModal.value = false
    toast.success(`Fournisseur « ${res.data.nom} » créé et sélectionné.`)
  } catch (err) {
    console.error('Erreur création rapide fournisseur:', err)
    toast.error(err.response?.data?.nom?.[0] || 'Erreur lors de la création du fournisseur.')
  } finally {
    quickSupplierSaving.value = false
  }
}

watch(
  () => route.query.vendeur,
  (vId) => {
    if (!SOLO_MODE && vId) {
      filters.value.vendeur = vId
      onFilterChange()
    }
  }
)

function onSyncEvent() {
  fetchSales()
}

onMounted(async () => {
  window.addEventListener('database-synced', onSyncEvent)
  if (!SOLO_MODE && route.query.vendeur) {
    filters.value.vendeur = route.query.vendeur
  }
  await fetchFormDependencies()
  await fetchSales()
  if (route.query.action === 'nouvelle') {
    openCreateSaleModal()
  }
})

onUnmounted(() => {
  clearTimeout(searchTimeout)
  window.removeEventListener('database-synced', onSyncEvent)
})
</script>

<style scoped>
.sales-view {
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

.w-full {
  width: 100%;
}

.mb-0 {
  margin-bottom: 0;
}

.flex-wrap-gap {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
}

/* Primary Vendor Bar (hidden in SOLO_MODE) */
.primary-vendor-bar {
  padding: 0.65rem 1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  background: var(--primary-soft);
  border-color: var(--primary-border);
}

.vendor-bar-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.vendor-bar-title {
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--primary-hover);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.vendor-bar-controls {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex: 1;
  max-width: 440px;
}

.vendor-bar-select {
  flex: 1;
  min-height: 32px;
  padding: 0.3rem 0.65rem;
  font-size: 0.82rem;
}

/* Compact Single-Row Toolbar Card */
.sales-toolbar-card {
  padding: 0.625rem 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
}

.toolbar-row {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  flex-wrap: nowrap;
  min-height: 34px;
}

.toolbar-search {
  position: relative;
  display: flex;
  align-items: center;
  flex: 1 1 200px;
  min-width: 170px;
}

.search-icon {
  position: absolute;
  left: 0.7rem;
  color: var(--text-muted);
  pointer-events: none;
}

.search-input {
  width: 100%;
  min-height: 32px;
  height: 32px;
  padding: 0 2rem 0 2.15rem;
  font-size: 0.82rem;
}

.btn-clear-search {
  position: absolute;
  right: 0.5rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 0.15rem;
  border-radius: var(--radius-xs);
}

.btn-clear-search:hover {
  color: var(--text-main);
  background: var(--bg-surface-3);
}

/* Period Segmented Control */
.period-segmented {
  display: inline-flex;
  align-items: center;
  flex-shrink: 0;
  height: 32px;
  padding: 2px;
  gap: 2px;
  background: var(--bg-input);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
}

.seg-btn {
  height: 26px;
  padding: 0 0.55rem;
  border: none;
  border-radius: var(--radius-xs);
  background: transparent;
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 0.76rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color var(--transition-fast), color var(--transition-fast);
}

.seg-btn:hover:not(.active) {
  color: var(--text-main);
  background: var(--bg-surface-2);
}

.seg-btn.active {
  background: var(--primary);
  color: var(--text-inverse);
}

/* Filter Drawer Toggle */
.toolbar-filter-toggle {
  flex-shrink: 0;
}

.btn-filter-active {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.btn-filter-active:hover:not(:disabled) {
  background: rgba(14, 165, 233, 0.2);
  border-color: var(--border-accent);
}

.filter-count-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: var(--radius-full);
  background: var(--primary);
  color: var(--text-inverse);
  font-size: 0.68rem;
  font-weight: 700;
  line-height: 1;
}

.toggle-chevron {
  transition: transform var(--transition-fast);
}

.toggle-chevron.open {
  transform: rotate(180deg);
}

/* Toolbar Sort */
.toolbar-sort {
  flex-shrink: 0;
}

.sort-select {
  min-height: 32px;
  height: 32px;
  padding: 0 0.6rem;
  font-size: 0.78rem;
  font-weight: 600;
  max-width: 165px;
}

/* Compact Summary Pill */
.toolbar-summary {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  flex-shrink: 0;
  height: 32px;
  padding: 0 0.7rem;
  border-radius: var(--radius-sm);
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  font-size: 0.76rem;
  white-space: nowrap;
}

.summary-count {
  color: var(--text-secondary);
  font-weight: 600;
}

.summary-sep {
  color: var(--text-muted);
}

.summary-total {
  font-weight: 700;
  font-size: 0.78rem;
}

.toolbar-cta {
  flex-shrink: 0;
}

.admin-only-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  height: 32px;
  padding: 0 0.65rem;
  border-radius: var(--radius-sm);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  color: var(--text-muted);
  font-size: 0.75rem;
  font-weight: 600;
  flex-shrink: 0;
}

/* Collapsible Advanced Filters Drawer */
.filters-drawer {
  padding-top: 0.75rem;
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.drawer-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.75rem;
}

.drawer-field {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  min-width: 0;
}

.drawer-label {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.drawer-control {
  width: 100%;
  min-height: 34px;
  height: 34px;
  padding: 0 0.65rem;
  font-size: 0.82rem;
}

.date-range-group,
.amount-range-group {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.date-input-wrap {
  position: relative;
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.date-prefix {
  position: absolute;
  left: 0.55rem;
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  pointer-events: none;
}

.date-input-wrap .drawer-control {
  padding-left: 1.95rem;
  padding-right: 0.4rem;
}

.amount-input-wrap {
  flex: 1;
  min-width: 0;
}

.range-dash {
  color: var(--text-muted);
  font-size: 0.8rem;
  flex-shrink: 0;
}

.drawer-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

/* Active Filter Chips Strip */
.active-chips-strip {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.4rem;
  padding-top: 0.55rem;
  border-top: 1px solid var(--border-subtle);
}

.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  height: 24px;
  padding: 0 0.5rem;
  border-radius: var(--radius-full);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  font-size: 0.73rem;
  color: var(--text-secondary);
}

.filter-chip strong {
  color: var(--text-main);
  font-weight: 600;
}

.chip-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}

.chip-remove {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  padding: 1px;
  border-radius: 50%;
  transition: color var(--transition-fast), background-color var(--transition-fast);
}

.chip-remove:hover {
  color: var(--rose-text);
  background: var(--rose-soft);
}

.chips-clear-all {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  height: 24px;
  padding: 0 0.5rem;
  border-radius: var(--radius-full);
  background: transparent;
  border: 1px dashed var(--border-default);
  color: var(--text-muted);
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
  transition: color var(--transition-fast), border-color var(--transition-fast);
}

.chips-clear-all:hover {
  color: var(--text-main);
  border-color: var(--border-strong);
}

/* Table */
.table-card {
  overflow: hidden;
  border: none;
  background: transparent;
  box-shadow: none;
}

.sales-table-scroll {
  overflow-x: auto;
}

.sales-data-table {
  table-layout: fixed;
  width: 100%;
  min-width: 820px;
}

.sales-data-table:not(.solo-table) {
  min-width: 980px;
}

.col-ref { width: 100px; }
.col-date { width: 120px; }
.col-client { width: auto; }
.col-vendor { width: 155px; }
.col-articles { width: 22%; }
.col-payment { width: 152px; min-width: 148px; }
.col-total { width: 125px; }
.col-actions { width: 110px; }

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

.th-content-end {
  justify-content: flex-end;
  width: 100%;
}

.th-right {
  text-align: right;
}

.sort-active {
  color: var(--primary-hover);
}

.sort-idle {
  color: var(--text-muted);
  opacity: 0.5;
}

.th-sticky-actions {
  position: sticky;
  right: 0;
  z-index: 2;
  background: var(--bg-inset);
  text-align: right;
  box-shadow: -8px 0 12px -8px rgba(2, 6, 23, 0.55);
}

.td-sticky-actions {
  position: sticky;
  right: 0;
  z-index: 1;
  background: var(--bg-surface-1);
  text-align: right;
  box-shadow: -8px 0 12px -8px rgba(2, 6, 23, 0.55);
  transition: background-color var(--transition-fast);
}

.sales-data-table tbody tr:hover td,
.sales-data-table tbody tr:hover .td-sticky-actions {
  background: var(--bg-surface-2);
}

/* Table Cells */
.sale-ref-col {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.2rem;
  min-width: 0;
}

.supplier-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  max-width: 100%;
  padding: 1px 5px;
  border-radius: var(--radius-xs);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  font-size: 0.68rem;
  font-weight: 600;
  line-height: 1.3;
}

.date-cell {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
}

.date-main {
  font-size: 0.82rem;
  color: var(--text-main);
  font-weight: 500;
}

.date-time {
  font-size: 0.72rem;
  color: var(--text-muted);
}

.client-cell {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  min-width: 0;
}

.client-name {
  font-weight: 700;
  color: var(--text-main);
  font-size: 0.84rem;
}

.client-sub {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  min-width: 0;
}

.client-phone {
  font-size: 0.72rem;
  color: var(--text-secondary);
  min-width: 0;
}

.muted-italic {
  color: var(--text-muted);
  font-style: italic;
}

.prov-badge {
  border-width: 1px;
  border-style: solid;
  padding: 0.1rem 0.42rem;
  font-size: 0.66rem;
  flex-shrink: 0;
}

.vendor-cell {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.vendor-name {
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--text-main);
}

.vendor-role {
  font-size: 0.7rem;
  color: var(--text-muted);
}

.articles-cell {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  min-width: 0;
}

.article-first {
  font-size: 0.82rem;
  color: var(--text-main);
  min-width: 0;
}

.article-extra-badge {
  flex-shrink: 0;
  padding: 0.12rem 0.4rem;
  font-size: 0.68rem;
}

.payment-badge {
  max-width: 100%;
  display: inline-block;
  vertical-align: middle;
  white-space: nowrap;
}

.td-total {
  text-align: right;
  font-size: 0.84rem;
}

.table-total-cell {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.2rem;
}

.table-discount-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.08rem 0.38rem;
  border-radius: var(--radius-full);
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  color: var(--amber-text);
  font-size: 0.66rem;
  font-weight: 700;
  line-height: 1.25;
  white-space: nowrap;
}

.actions-cell-group {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.3rem;
}

.action-btn:hover:not(:disabled) {
  border-color: var(--primary-border);
  color: var(--primary-hover);
  background: var(--primary-soft);
}

.action-btn-danger:hover:not(:disabled) {
  border-color: var(--rose-border);
  color: var(--rose-text);
  background: var(--rose-soft);
}

/* Empty State */
.empty-cell {
  padding: 2.75rem 1rem !important;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 0.55rem;
}

.empty-icon-well {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-lg);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 0.25rem;
}

.empty-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-main);
}

.empty-subtitle {
  font-size: 0.82rem;
  color: var(--text-muted);
  max-width: 360px;
}

.empty-actions {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  margin-top: 0.5rem;
}

/* Modal Shared Header Styles */
.sale-modal-header-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-width: 0;
}

.modal-icon-well {
  width: 38px;
  height: 38px;
  border-radius: var(--radius-md);
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.sale-modal-heading {
  min-width: 0;
}

.sale-modal-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}

.sale-modal-subtitle {
  font-size: 0.78rem;
  color: var(--text-muted);
  margin: 0.1rem 0 0;
}

.modal-close-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  flex-shrink: 0;
  border: 1px solid transparent;
  border-radius: var(--radius-xs);
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
  transition: background-color var(--transition-fast), color var(--transition-fast), border-color var(--transition-fast);
}

.modal-close-btn:hover:not(:disabled) {
  background: var(--bg-surface-3);
  border-color: var(--border-default);
  color: var(--text-main);
}

.detail-header-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-shrink: 0;
}

/* Sale Form Inside BaseModal */
.sale-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.sale-fields-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.9rem 1rem;
}

.sale-fields-grid.is-solo-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.field-label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  min-height: 20px;
  margin-bottom: 0.25rem;
}

.label-with-icon {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  white-space: nowrap;
}

.label-actions-inline {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  flex-shrink: 0;
}

.field-action-btn,
.field-action-link {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  background: transparent;
  border: none;
  padding: 0;
  color: var(--primary-hover);
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 600;
  text-decoration: none;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
}

.field-action-btn:hover,
.field-action-link:hover {
  text-decoration: underline;
}

.field-chip-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.1rem 0.45rem;
  border-radius: var(--radius-xs);
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
  font-family: var(--font-sans);
  font-size: 0.68rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
}

.field-chip-btn:hover {
  background: rgba(14, 165, 233, 0.2);
}

.field-optional-tag {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--text-muted);
  white-space: nowrap;
}

/* Global Supplier 2-col Panel */
.global-supplier-panel {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.9rem 1rem;
  padding: 0.85rem 1rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

/* Articles Table Card inside Modal */
.sale-items-card {
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  overflow: visible;
}

.sale-items-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.65rem 0.95rem;
  background: var(--bg-inset);
  border-bottom: 1px solid var(--border-subtle);
  border-radius: var(--radius-md) var(--radius-md) 0 0;
}

.sale-items-title {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.84rem;
  font-weight: 700;
  color: var(--text-main);
}

.sale-items-head {
  display: grid;
  grid-template-columns: minmax(260px, 2fr) 76px 155px 125px 36px;
  gap: 0.75rem;
  padding: 0.5rem 0.95rem;
  border-bottom: 1px solid var(--border-subtle);
  font-size: 0.68rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  color: var(--text-muted);
  align-items: center;
}

.sale-items-body {
  display: flex;
  flex-direction: column;
}

.sale-item-group {
  border-bottom: 1px solid var(--border-subtle);
  padding: 0.65rem 0.95rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  position: relative;
}

.sale-item-group:last-child {
  border-bottom: none;
}

.sale-item-group:focus-within {
  z-index: 40;
}

.sale-item-row {
  display: grid;
  grid-template-columns: minmax(260px, 2fr) 76px 155px 125px 36px;
  gap: 0.75rem;
  align-items: start;
}

.item-col-product,
.item-col-qty,
.item-col-price {
  min-width: 0;
}

.item-col-price {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.price-reset-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  background: transparent;
  border: none;
  padding: 0;
  color: var(--primary-hover);
  font-family: var(--font-sans);
  font-size: 0.68rem;
  font-weight: 600;
  cursor: pointer;
  text-align: left;
}

.price-reset-btn:hover {
  text-decoration: underline;
}

.item-col-subtotal {
  min-height: 36px;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  justify-content: center;
  gap: 0.1rem;
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--emerald-text);
  line-height: 1.2;
}

.subtotal-gross {
  font-size: 0.72rem;
  font-weight: 500;
  color: var(--text-muted);
  text-decoration: line-through;
}

.subtotal-net {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--emerald-text);
}

.item-col-remove {
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* Collapsible Per-Line Supplier & Discount Toggles */
.line-supplier-toggle-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.line-discount-toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  background: transparent;
  border: 1px solid transparent;
  padding: 0.12rem 0.4rem;
  border-radius: var(--radius-xs);
  color: var(--text-muted);
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
  transition: color var(--transition-fast), background-color var(--transition-fast), border-color var(--transition-fast);
}

.line-discount-toggle-btn:hover,
.line-discount-toggle-btn.expanded {
  color: var(--primary-hover);
  background: var(--primary-soft);
  border-color: var(--primary-border);
}

.line-discount-toggle-btn.active {
  color: var(--amber-text);
  background: var(--amber-soft);
  border-color: var(--amber-border);
}

.line-discount-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.55rem;
  padding: 0.5rem 0.65rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
}

.line-disc-type {
  flex: 0 0 148px;
  min-width: 120px;
}

.line-disc-val {
  flex: 0 0 140px;
  min-width: 110px;
}

.line-disc-preview {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 140px;
}

.disc-preview-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.18rem 0.5rem;
  border-radius: var(--radius-full);
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  color: var(--amber-text);
  font-size: 0.72rem;
  font-weight: 700;
  white-space: nowrap;
}

.disc-error-inline {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  color: var(--rose-text);
  font-size: 0.72rem;
  font-weight: 600;
}

.form-input.is-invalid {
  border-color: var(--rose-border);
}

.form-input.is-invalid:focus {
  border-color: var(--rose);
  box-shadow: 0 0 0 3px var(--rose-soft);
}

/* Order-Level Discount Panel */
.order-discount-panel {
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
  padding: 0.85rem 1rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.order-discount-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.order-discount-title-wrap {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.order-discount-title {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--text-main);
}

.discount-segmented {
  display: inline-flex;
  align-items: center;
  padding: 2px;
  gap: 2px;
  background: var(--bg-input);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
}

.disc-seg-btn {
  height: 26px;
  padding: 0 0.6rem;
  border: none;
  border-radius: var(--radius-xs);
  background: transparent;
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 0.75rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color var(--transition-fast), color var(--transition-fast);
}

.disc-seg-btn:hover:not(.active) {
  color: var(--text-main);
  background: var(--bg-surface-2);
}

.disc-seg-btn.active {
  background: var(--primary);
  color: var(--text-inverse);
}

.order-discount-body {
  display: grid;
  grid-template-columns: minmax(220px, 1fr) minmax(240px, 1.3fr);
  gap: 0.85rem 1rem;
  padding-top: 0.65rem;
  border-top: 1px solid var(--border-subtle);
}

.order-disc-value-group,
.order-disc-motif-group {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  min-width: 0;
}

.order-disc-input-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.order-disc-input {
  flex: 1 1 140px;
  min-width: 120px;
}

.percent-chips {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
}

.percent-chip-btn {
  height: 32px;
  padding: 0 0.55rem;
  border-radius: var(--radius-xs);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 0.74rem;
  font-weight: 700;
  cursor: pointer;
  transition: background-color var(--transition-fast), color var(--transition-fast), border-color var(--transition-fast);
}

.percent-chip-btn:hover:not(.active) {
  color: var(--text-main);
  border-color: var(--border-strong);
}

.percent-chip-btn.active {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.disc-error-msg {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  margin: 0;
  color: var(--rose-text);
  font-size: 0.74rem;
  font-weight: 600;
}

.line-supplier-toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  background: transparent;
  border: none;
  padding: 0.1rem 0.25rem;
  border-radius: var(--radius-xs);
  color: var(--text-muted);
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
  transition: color var(--transition-fast), background-color var(--transition-fast);
}

.line-supplier-toggle-btn:hover,
.line-supplier-toggle-btn.expanded {
  color: var(--primary-hover);
  background: var(--primary-soft);
}

.line-supplier-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--primary);
}

.line-supplier-fields {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.65rem;
  padding: 0.55rem 0.65rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
}

.line-sup-field {
  min-width: 0;
}

.line-sup-control {
  width: 100%;
  min-height: 32px;
  height: 32px;
  font-size: 0.78rem;
  padding: 0 0.6rem;
}

.line-sup-order-wrap {
  position: relative;
  display: flex;
  align-items: center;
}

.line-sup-icon {
  position: absolute;
  left: 0.55rem;
  pointer-events: none;
}

.line-sup-order-input {
  padding-left: 1.7rem;
}

/* Sticky Sale Footer */
.sale-footer-layout {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
}

.sale-footer-summary {
  display: flex;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
}

.sale-total-block {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.sale-total-breakdown {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.4rem;
  font-size: 0.74rem;
  color: var(--text-secondary);
}

.breakdown-item strong {
  color: var(--text-main);
  font-weight: 600;
}

.breakdown-discount,
.breakdown-discount strong {
  color: var(--amber-text);
}

.breakdown-sep {
  color: var(--text-muted);
}

.sale-net-row {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}

.sale-total-label {
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.sale-total-value {
  font-size: 1.45rem;
  font-weight: 800;
  line-height: 1;
}

.margin-guardrail-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.38rem 0.75rem;
  border-radius: var(--radius-full);
  font-size: 0.78rem;
  font-weight: 700;
  border: 1px solid var(--border-default);
  white-space: nowrap;
}

.margin-guardrail-pill.is-healthy {
  background: var(--emerald-soft);
  border-color: var(--emerald-border);
  color: var(--emerald-text);
}

.margin-guardrail-pill.is-low {
  background: var(--amber-soft);
  border-color: var(--amber-border);
  color: var(--amber-text);
}

.margin-guardrail-pill.is-loss {
  background: var(--rose-soft);
  border-color: var(--rose-border);
  color: var(--rose-text);
}

.sale-footer-actions {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

/* Detail Modal Content */
.detail-content {
  display: flex;
  flex-direction: column;
  gap: 1.1rem;
}

.detail-meta-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.85rem;
  padding: 0.95rem 1rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.detail-meta-grid.is-multi-user {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

.meta-cell {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
}

.meta-cell-total {
  text-align: right;
}

.meta-label {
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.meta-value {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--text-main);
}

.meta-sub {
  font-size: 0.74rem;
  color: var(--text-secondary);
}

.meta-suppliers-list {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  margin-top: 0.2rem;
}

.meta-add-btn {
  background: transparent;
  border: none;
  padding: 0;
  margin-left: 0.3rem;
  color: var(--primary-hover);
  font-size: 0.74rem;
  font-weight: 600;
  cursor: pointer;
}

.meta-add-btn:hover {
  text-decoration: underline;
}

.meta-total {
  font-size: 1.05rem;
  font-weight: 800;
  margin-top: 0.15rem;
}

.order-copy-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0.14rem 0.45rem;
  border-radius: var(--radius-xs);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  color: var(--text-secondary);
  font-size: 0.72rem;
  font-weight: 600;
}

.btn-copy-inline {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: none;
  padding: 0;
  color: var(--text-muted);
  cursor: pointer;
}

.btn-copy-inline:hover {
  color: var(--primary-hover);
}

.detail-section-title {
  font-size: 0.74rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.detail-items-list {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.detail-item-card {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding: 0.85rem 1rem;
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.detail-item-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 1rem;
}

.detail-prod-info {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  flex: 1;
  min-width: 0;
}

.detail-prod-thumb {
  width: 42px;
  height: 42px;
  border-radius: var(--radius-sm);
  overflow: hidden;
  border: 1px solid var(--border-default);
  background: var(--bg-inset);
  flex-shrink: 0;
}

.detail-prod-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.detail-prod-fallback {
  width: 42px;
  height: 42px;
  border-radius: var(--radius-sm);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.detail-prod-text {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  min-width: 0;
}

.detail-item-badges {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
  margin-top: 0.15rem;
}

.supplier-ext-link {
  display: inline-flex;
  align-items: center;
  color: var(--primary-hover);
  margin-left: 0.15rem;
}

.detail-item-pricing {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.15rem;
  flex-shrink: 0;
}

.detail-line-gross {
  font-size: 0.74rem;
  color: var(--text-muted);
  text-decoration: line-through;
}

.detail-line-disc-pill {
  display: inline-flex;
  align-items: center;
  padding: 0.1rem 0.42rem;
  border-radius: var(--radius-full);
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  color: var(--amber-text);
  font-size: 0.68rem;
  font-weight: 700;
  white-space: nowrap;
}

.detail-totals-card {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  padding: 0.85rem 1rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.detail-total-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.detail-total-row.is-discount {
  color: var(--amber-text);
  font-weight: 600;
}

.detail-motif-tag {
  font-weight: 500;
  color: var(--text-muted);
}

.detail-total-row.is-final {
  padding-top: 0.5rem;
  margin-top: 0.15rem;
  border-top: 1px solid var(--border-subtle);
  font-size: 0.94rem;
  font-weight: 800;
  color: var(--text-main);
}

.detail-guides-wrap {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.guide-box {
  padding: 0.7rem 0.85rem;
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  border-radius: var(--radius-sm);
}

.guide-box-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.45rem;
}

.guide-box-label {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--primary-hover);
}

.guide-pre {
  margin: 0;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--text-secondary);
  white-space: pre-wrap;
  line-height: 1.45;
}

.quick-form {
  display: flex;
  flex-direction: column;
}

/* Responsive adjustments */
@media (max-width: 1180px) {
  .toolbar-row {
    flex-wrap: wrap;
  }
  .toolbar-search {
    flex: 1 1 240px;
  }
}

@media (max-width: 900px) {
  .drawer-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .sale-fields-grid.is-solo-grid {
    grid-template-columns: 1fr;
  }
  .detail-meta-grid,
  .detail-meta-grid.is-multi-user {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .meta-cell-total {
    text-align: left;
  }
}

@media (max-width: 680px) {
  .drawer-grid,
  .sale-fields-grid,
  .global-supplier-panel,
  .line-supplier-fields,
  .order-discount-body {
    grid-template-columns: 1fr;
  }
  .sale-items-head {
    display: none;
  }
  .sale-item-row {
    grid-template-columns: 1fr 1fr;
  }
  .item-col-product {
    grid-column: 1 / -1;
  }
}
</style>
