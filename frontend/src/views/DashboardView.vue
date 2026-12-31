<template>
  <div class="dashboard-view">
    <!-- NON-SOLO HEADER (avoid duplicate H1 below TopNavbar in SOLO_MODE) -->
    <div v-if="!SOLO_MODE" class="dashboard-header">
      <div>
        <h1 class="text-xl font-bold">Tableau de bord</h1>
        <p class="text-muted text-sm">Performance des ventes et trésorerie en temps réel</p>
      </div>
      <div class="header-actions">
        <button @click="loadDashboard" class="btn btn-secondary btn-sm" :disabled="loading">
          <RefreshCw :size="15" :class="{ 'spin-icon': loading }" />
          <span>Actualiser</span>
        </button>
      </div>
    </div>

    <!-- ================================================================
         ROW 1 — SOLO-FOUNDER COMPACT SINGLE-ROW CONTROLS (~44px)
         ================================================================ -->
    <div v-if="SOLO_MODE" class="card solo-toolbar">
      <div class="solo-toolbar-row">
        <div class="solo-toolbar-left">
          <!-- Period Segmented Control -->
          <div class="dash-period-presets" role="group" aria-label="Période">
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === 'all' }"
              @click="setPeriodPreset('all')"
            >
              Tout
            </button>
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === 'today' }"
              @click="setPeriodPreset('today')"
            >
              Aujourd'hui
            </button>
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === '7d' }"
              @click="setPeriodPreset('7d')"
            >
              7 jours
            </button>
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === 'month' }"
              @click="setPeriodPreset('month')"
            >
              Ce mois
            </button>
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === 'custom' }"
              @click="toggleCustomDates"
              title="Filtrer sur un intervalle de dates personnalisé"
            >
              <Calendar :size="12" />
              <span>Dates</span>
            </button>
          </div>

          <!-- Inline Custom Dates -->
          <div v-if="filters.periode === 'custom'" class="solo-inline-dates">
            <label for="solo-date-debut" class="solo-date-lbl">Du</label>
            <input
              id="solo-date-debut"
              name="date_debut"
              v-model="filters.date_debut"
              @change="onCustomDateChange"
              type="date"
              class="form-input solo-date-input"
            />
            <label for="solo-date-fin" class="solo-date-lbl">Au</label>
            <input
              id="solo-date-fin"
              name="date_fin"
              v-model="filters.date_fin"
              @change="onCustomDateChange"
              type="date"
              class="form-input solo-date-input"
            />
          </div>

          <!-- Provenances Multi-Select -->
          <MultiSelectDropdown
            v-model="filters.provenances"
            :options="provenanceOptions"
            label="Provenances"
            placeholder="Toutes provenances"
            :icon="Globe"
            compact
            @change="loadDashboard"
          />

          <!-- Règlements Multi-Select -->
          <MultiSelectDropdown
            v-model="filters.methodes_paiement"
            :options="paymentMethodOptions"
            label="Règlements"
            placeholder="Tous règlements"
            :icon="CreditCard"
            compact
            @change="loadDashboard"
          />

          <button
            v-if="hasActiveFilters"
            @click="resetFilters"
            type="button"
            class="btn btn-ghost btn-sm solo-reset-btn"
            title="Réinitialiser les filtres"
          >
            <RotateCcw :size="13" />
            <span>Réinitialiser</span>
          </button>
        </div>

        <div class="solo-toolbar-right">
          <button
            v-if="isSuperAdmin"
            type="button"
            class="btn btn-secondary btn-sm"
            :disabled="isSyncingSheet"
            @click="syncGoogleSheet"
            title="Synchroniser les revenus nets vers Google Sheet"
          >
            <FileSpreadsheet :size="14" :class="{ 'spin-icon': isSyncingSheet }" />
            <span>{{ isSyncingSheet ? 'Synchro...' : 'Sync Google Sheet' }}</span>
          </button>
          <button
            type="button"
            class="btn-icon solo-refresh-btn"
            :disabled="loading"
            @click="loadDashboard"
            title="Actualiser"
            aria-label="Actualiser le tableau de bord"
          >
            <RefreshCw :size="14" :class="{ 'spin-icon': loading }" />
          </button>
        </div>
      </div>

      <!-- Active Filters Strip (only renders when a filter is active) -->
      <div v-if="hasActiveFilters" class="dash-active-filters-bar">
        <span class="text-xs text-muted">Filtres actifs :</span>
        <span
          v-for="pId in filters.provenances"
          :key="'sp-' + pId"
          class="filter-pill"
          :style="{
            borderColor: getProvenanceStyle(getProvenanceLabel(pId)).border,
            color: getProvenanceStyle(getProvenanceLabel(pId)).text
          }"
        >
          <span class="pill-dot" :style="{ backgroundColor: getProvenanceStyle(getProvenanceLabel(pId)).dot }"></span>
          <span>{{ getProvenanceLabel(pId) }}</span>
          <button type="button" @click="removeProvenanceFilter(pId)" class="pill-remove-btn" aria-label="Retirer ce filtre">
            <X :size="11" />
          </button>
        </span>
        <span
          v-for="mId in filters.methodes_paiement"
          :key="'sm-' + mId"
          class="filter-pill"
        >
          <span>{{ getPaymentMethodLabel(mId) }}</span>
          <button type="button" @click="removePaymentFilter(mId)" class="pill-remove-btn" aria-label="Retirer ce filtre">
            <X :size="11" />
          </button>
        </span>
        <span v-if="filters.periode !== 'all'" class="filter-pill">
          <span>{{ activePeriodLabel }}</span>
          <button type="button" @click="setPeriodPreset('all')" class="pill-remove-btn" aria-label="Retirer le filtre de période">
            <X :size="11" />
          </button>
        </span>
      </div>
    </div>

    <!-- ================================================================
         TEAM MODE FILTER BAR (!SOLO_MODE)
         ================================================================ -->
    <div v-else class="dashboard-filter-bar card">
      <div class="dash-filters-row">
        <!-- 1. FILTRE VENDEUR / USER-AFFILIÉ -->
        <div class="filter-group-dash filter-vendor-dash">
          <span class="filter-label-dash">
            <Users :size="13" class="text-primary" />
            <span>Vendeur / Affilié</span>
          </span>
          <div class="vendor-input-group">
            <SearchableSelect
              v-model="filters.vendeur"
              :options="vendorFilterOptions"
              placeholder="Toute l'équipe (Global)"
              search-placeholder="Rechercher un vendeur..."
              compact
              @change="loadDashboard"
            />
            <button
              v-if="user?.id"
              type="button"
              @click="toggleMyDashboard"
              class="btn btn-xs btn-my-shortcut"
              :class="String(filters.vendeur) === String(user.id) ? 'btn-primary' : 'btn-secondary'"
              title="Filtrer sur mon compte uniquement"
            >
              <Zap :size="12" />
              <span>Moi</span>
            </button>
          </div>
        </div>

        <!-- 2. PÉRIODE RAPIDE -->
        <div class="filter-group-dash">
          <span class="filter-label-dash">
            <Calendar :size="13" class="text-primary" />
            <span>Période</span>
          </span>
          <div class="dash-period-presets" role="group" aria-label="Période">
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === 'all' }"
              @click="setPeriodPreset('all')"
            >
              Tout
            </button>
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === 'today' }"
              @click="setPeriodPreset('today')"
            >
              Aujourd'hui
            </button>
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === '7d' }"
              @click="setPeriodPreset('7d')"
            >
              7 jours
            </button>
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === 'month' }"
              @click="setPeriodPreset('month')"
            >
              Ce mois
            </button>
            <button
              type="button"
              class="dash-preset-btn"
              :class="{ active: filters.periode === 'custom' }"
              @click="filters.periode = 'custom'"
            >
              Dates
            </button>
          </div>
        </div>

        <!-- Dates personnalisées -->
        <div v-if="filters.periode === 'custom'" class="filter-group-dash custom-dates-group">
          <label for="team-date-debut" class="filter-label-dash">
            <span>Intervalle de dates</span>
          </label>
          <div class="dash-date-inputs">
            <input
              id="team-date-debut"
              name="team_date_debut"
              v-model="filters.date_debut"
              @change="onCustomDateChange"
              type="date"
              class="form-input date-input-dash"
              aria-label="Date de début"
            />
            <span class="sep">-</span>
            <input
              id="team-date-fin"
              name="team_date_fin"
              v-model="filters.date_fin"
              @change="onCustomDateChange"
              type="date"
              class="form-input date-input-dash"
              aria-label="Date de fin"
            />
          </div>
        </div>

        <!-- 3. MODE DE PAIEMENT (MULTI-SÉLECTION) -->
        <div class="filter-group-dash">
          <span class="filter-label-dash">
            <CreditCard :size="13" class="text-primary" />
            <span>Règlement</span>
          </span>
          <MultiSelectDropdown
            v-model="filters.methodes_paiement"
            :options="paymentMethodOptions"
            label="Règlements"
            placeholder="Tous règlements"
            :icon="CreditCard"
            compact
            @change="loadDashboard"
          />
        </div>

        <!-- 4. CLIENT -->
        <div class="filter-group-dash filter-client-dash">
          <span class="filter-label-dash">
            <User :size="13" class="text-primary" />
            <span>Client</span>
          </span>
          <SearchableSelect
            v-model="filters.client"
            :options="clientFilterOptions"
            placeholder="Tous les clients"
            search-placeholder="Rechercher client (nom, tél)..."
            compact
            @change="loadDashboard"
          />
        </div>

        <!-- 5. PROVENANCE (MULTI-SÉLECTION) -->
        <div class="filter-group-dash">
          <span class="filter-label-dash">
            <Globe :size="13" class="text-primary" />
            <span>Provenance</span>
          </span>
          <MultiSelectDropdown
            v-model="filters.provenances"
            :options="provenanceOptions"
            label="Provenances"
            placeholder="Toutes provenances"
            :icon="Globe"
            compact
            @change="loadDashboard"
          />
        </div>

        <!-- Reset Button -->
        <div v-if="hasActiveFilters" class="filter-group-dash reset-group">
          <button @click="resetFilters" type="button" class="btn btn-secondary btn-sm" title="Réinitialiser">
            <RotateCcw :size="14" />
            <span>Réinitialiser</span>
          </button>
        </div>
      </div>

      <!-- Quick Provenance Chips Bar (non-solo only) -->
      <div v-if="provenancesList.length > 0" class="dash-provenance-chips-bar">
        <div class="quick-bar-label">
          <Globe :size="13" class="text-primary" />
          <span>Canaux rapides :</span>
        </div>
        <div class="quick-chips-scroll">
          <button
            type="button"
            class="prov-chip-btn"
            :class="{ 'active-all': filters.provenances.length === 0 }"
            @click="clearProvenancesFilter"
            title="Toutes les provenances"
          >
            <Globe :size="12" />
            <span>Toutes</span>
          </button>
          <button
            v-for="prov in provenancesList"
            :key="prov.id"
            type="button"
            class="prov-chip-btn"
            :class="{ active: filters.provenances.includes(prov.id) }"
            :style="getProvenanceChipStyle(prov)"
            @click="toggleProvenanceFilter(prov.id)"
          >
            <span class="chip-dot" :style="{ backgroundColor: getProvenanceStyle(prov.label).dot }"></span>
            <span>{{ prov.label }}</span>
            <Check v-if="filters.provenances.includes(prov.id)" :size="12" class="chip-check" />
          </button>
        </div>
      </div>

      <!-- Active Filters Recap Bar -->
      <div v-if="hasActiveFilters" class="dash-active-filters-bar">
        <span class="text-xs text-muted">Données actuellement filtrées par :</span>
        <span v-if="activeVendorName" class="filter-pill">
          Vendeur : <strong>{{ activeVendorName }}</strong>
          <button type="button" @click="filters.vendeur = ''; loadDashboard()" class="pill-remove-btn" aria-label="Retirer filtre vendeur"><X :size="11" /></button>
        </span>
        <span v-if="activeClientName" class="filter-pill">
          Client : <strong>{{ activeClientName }}</strong>
          <button type="button" @click="filters.client = ''; loadDashboard()" class="pill-remove-btn" aria-label="Retirer filtre client"><X :size="11" /></button>
        </span>
        <span
          v-for="pId in filters.provenances"
          :key="'dp-' + pId"
          class="filter-pill"
          :style="{
            borderColor: getProvenanceStyle(getProvenanceLabel(pId)).border,
            color: getProvenanceStyle(getProvenanceLabel(pId)).text
          }"
        >
          <span class="pill-dot" :style="{ backgroundColor: getProvenanceStyle(getProvenanceLabel(pId)).dot }"></span>
          Provenance : <strong>{{ getProvenanceLabel(pId) }}</strong>
          <button type="button" @click="removeProvenanceFilter(pId)" class="pill-remove-btn" aria-label="Retirer filtre provenance"><X :size="11" /></button>
        </span>
        <span
          v-for="mId in filters.methodes_paiement"
          :key="'dm-' + mId"
          class="filter-pill"
        >
          Règlement : <strong>{{ getPaymentMethodLabel(mId) }}</strong>
          <button type="button" @click="removePaymentFilter(mId)" class="pill-remove-btn" aria-label="Retirer filtre règlement"><X :size="11" /></button>
        </span>
        <span v-if="filters.periode !== 'all'" class="filter-pill">
          Période : <strong>{{ activePeriodLabel }}</strong>
          <button type="button" @click="setPeriodPreset('all')" class="pill-remove-btn" aria-label="Retirer filtre période"><X :size="11" /></button>
        </span>
      </div>
    </div>

    <!-- ================================================================
         ROW 2 — 4-COLUMN SOLO KPI STRIP
         ================================================================ -->
    <div v-if="SOLO_MODE" class="solo-kpi-grid">
      <!-- 1. Chiffre d'affaires -->
      <div class="card solo-kpi-card">
        <div class="solo-kpi-top">
          <span class="solo-kpi-label">Chiffre d'affaires</span>
          <div class="solo-kpi-icon icon-primary">
            <DollarSign :size="16" />
          </div>
        </div>
        <template v-if="loading && !hasLoadedOnce">
          <span class="skeleton-bar kpi-skel-val"></span>
          <span class="skeleton-bar kpi-skel-sub"></span>
        </template>
        <template v-else>
          <div class="solo-kpi-value">{{ formatAriary(totalRevenue) }}</div>
          <div v-if="totalDiscounts > 0" class="solo-kpi-sub">
            Dont <span class="money text-main">{{ formatAriary(totalDiscounts) }}</span> de remises accordées
          </div>
          <div v-else class="solo-kpi-sub">Sur la période sélectionnée</div>
        </template>
      </div>

      <!-- 2. Marge nette -->
      <div class="card solo-kpi-card solo-kpi-margin">
        <div class="solo-kpi-top">
          <span class="solo-kpi-label">Marge nette</span>
          <div class="solo-kpi-icon icon-emerald">
            <TrendingUp :size="16" />
          </div>
        </div>
        <template v-if="loading && !hasLoadedOnce">
          <span class="skeleton-bar kpi-skel-val"></span>
          <span class="skeleton-bar kpi-skel-sub"></span>
        </template>
        <template v-else>
          <div class="solo-kpi-value text-emerald">{{ formatAriary(netMargin) }}</div>
          <div class="solo-kpi-sub">
            Taux de marge : <strong class="tabular-nums text-emerald">{{ marginRate }}%</strong>
          </div>
        </template>
      </div>

      <!-- 3. Ventes réalisées -->
      <div class="card solo-kpi-card">
        <div class="solo-kpi-top">
          <span class="solo-kpi-label">Ventes réalisées</span>
          <div class="solo-kpi-icon icon-amber">
            <ShoppingCart :size="16" />
          </div>
        </div>
        <template v-if="loading && !hasLoadedOnce">
          <span class="skeleton-bar kpi-skel-val kpi-skel-short"></span>
          <span class="skeleton-bar kpi-skel-sub"></span>
        </template>
        <template v-else>
          <div class="solo-kpi-value tabular-nums">{{ formatNumber(salesCount) }}</div>
          <div class="solo-kpi-sub">
            Panier moyen : <span class="money text-main">{{ formatAriary(avgBasket) }}</span>
          </div>
        </template>
      </div>

      <!-- 4. Coût d'achat licences -->
      <div class="card solo-kpi-card">
        <div class="solo-kpi-top">
          <span class="solo-kpi-label">Coût d'achat licences</span>
          <div class="solo-kpi-icon icon-slate">
            <Layers :size="16" />
          </div>
        </div>
        <template v-if="loading && !hasLoadedOnce">
          <span class="skeleton-bar kpi-skel-val"></span>
          <span class="skeleton-bar kpi-skel-sub"></span>
        </template>
        <template v-else>
          <div class="solo-kpi-value text-secondary">{{ formatAriary(purchaseCost) }}</div>
          <div class="solo-kpi-sub">
            <span class="tabular-nums">{{ costRatio }}%</span> du CA
          </div>
        </template>
      </div>
    </div>

    <!-- ================================================================
         TEAM MODE BANNER, KPIs & COMMISSION SECTIONS (!SOLO_MODE)
         ================================================================ -->
    <template v-if="!SOLO_MODE">
      <!-- Espace Spécial Gestionnaire de Communauté -->
      <div v-if="isCommunityManager" class="card cm-banner-card animate-fade">
        <div class="cm-banner-left">
          <div class="cm-badge-icon">
            <Award :size="24" />
          </div>
          <div>
            <div class="cm-role-pill">Espace Gestionnaire de Communauté</div>
            <h2 class="cm-banner-title">Tableau de Bord &amp; Commissions</h2>
            <p class="cm-banner-desc">
              Commission directe de <strong>{{ data?.commission_cm?.config?.taux_commission || 20 }}%</strong> sur la marge brute réalisée sur vos canaux d'acquisition (Facebook, WhatsApp...).
            </p>
          </div>
        </div>
        <div class="cm-banner-right">
          <div class="cm-hero-stat">
            <span class="cm-hero-label">Ma Commission Réalisée</span>
            <span class="cm-hero-val money text-primary">{{ formatAriary(data?.commission_cm?.commission_due || 0) }}</span>
            <span class="cm-hero-sub">{{ formatNumber(data?.commission_cm?.nb_ventes || 0) }} vente(s) éligible(s)</span>
          </div>
        </div>
      </div>

      <!-- Team KPI Cards Row -->
      <div class="kpi-grid">
        <div class="card kpi-card">
          <div class="kpi-header">
            <span class="kpi-title">Chiffre d'affaires</span>
            <div class="kpi-icon-box icon-primary">
              <DollarSign :size="18" />
            </div>
          </div>
          <div class="kpi-value money">{{ formatAriary(totalRevenue) }}</div>
          <div class="kpi-subtext">
            <span class="badge badge-primary">Volume encaissé</span>
          </div>
        </div>

        <div class="card kpi-card">
          <div class="kpi-header">
            <span class="kpi-title">Marge nette estimée</span>
            <div class="kpi-icon-box icon-emerald">
              <TrendingUp :size="18" />
            </div>
          </div>
          <div class="kpi-value money text-emerald">{{ formatAriary(netMargin) }}</div>
          <div class="kpi-subtext">
            <span class="badge badge-success">Taux : {{ marginRate }}%</span>
          </div>
        </div>

        <div class="card kpi-card">
          <div class="kpi-header">
            <span class="kpi-title">Nombre de ventes</span>
            <div class="kpi-icon-box icon-amber">
              <ShoppingCart :size="18" />
            </div>
          </div>
          <div class="kpi-value tabular-nums">{{ formatNumber(salesCount) }}</div>
          <div class="kpi-subtext">
            <span class="badge badge-warning">Panier moy. {{ formatAriary(avgBasket) }}</span>
          </div>
        </div>

        <div v-if="isSuperAdmin || isCommunityManager" class="card kpi-card">
          <div class="kpi-header">
            <span class="kpi-title">Commission Gestionnaire</span>
            <div class="kpi-icon-box icon-slate">
              <Award :size="18" />
            </div>
          </div>
          <div class="kpi-value money text-secondary">{{ formatAriary(data?.commission_cm?.commission_due || 0) }}</div>
          <div class="kpi-subtext flex justify-between items-center">
            <span class="badge badge-neutral">
              {{ data?.commission_cm?.config?.taux_commission || 20 }}% sur marge
            </span>
            <button
              v-if="isSuperAdmin"
              type="button"
              @click="openCmConfigModal"
              class="btn-config-shortcut"
              title="Configurer les règles de commission de la Gestionnaire"
            >
              <Sliders :size="12" />
              <span>Règles</span>
            </button>
          </div>
        </div>

        <div v-if="(isSuperAdmin || isMediaBuyer) && (data?.commission_media_buyer?.commission_due > 0)" class="card kpi-card">
          <div class="kpi-header">
            <span class="kpi-title">Commission Media Buyer</span>
            <div class="kpi-icon-box icon-amber">
              <Target :size="18" />
            </div>
          </div>
          <div class="kpi-value money text-amber">{{ formatAriary(data?.commission_media_buyer?.commission_due || 0) }}</div>
          <div class="kpi-subtext">
            <span class="badge badge-warning">Historique MB</span>
          </div>
        </div>

        <div v-if="isSuperAdmin" class="card kpi-card kpi-card-net-admin">
          <div class="kpi-header">
            <span class="kpi-title">Revenu net entreprise</span>
            <div class="kpi-icon-box icon-emerald">
              <Wallet :size="18" />
            </div>
          </div>
          <div class="kpi-value money text-emerald">{{ formatAriary(data?.admin_finance?.revenu_net ?? data?.kpis?.revenu_net ?? 0) }}</div>
          <div class="kpi-subtext">
            <span class="badge badge-success" title="Formule : Marge Nette - Commission CM - Commission Media Buyer">
              Marge Nette - Commission CM - Commission Media Buyer
            </span>
          </div>
        </div>
      </div>

      <!-- SECTION BILAN FINANCIER & REVENU NET ADMINISTRATEUR -->
      <div class="card admin-finance-section animate-fade" v-if="isSuperAdmin">
        <div class="af-header">
          <div class="af-header-title-wrap">
            <div class="af-icon-badge">
              <Wallet :size="18" />
            </div>
            <div>
              <div class="af-title-row">
                <h3 class="af-title">Bilan Financier &amp; Revenu Net Administrateur</h3>
                <span class="badge badge-primary">Formule : Marge Nette - Commission CM - Commission Media Buyer</span>
              </div>
              <p class="text-xs text-muted">
                Décomposition du résultat financier net réel pour la période et les filtres sélectionnés.
              </p>
            </div>
          </div>
          <div class="af-header-actions">
            <button
              type="button"
              class="btn btn-primary btn-sm"
              :disabled="isSyncingSheet"
              @click="syncGoogleSheet"
              title="Envoyer le revenu net calculé vers Google Sheet"
            >
              <FileSpreadsheet :size="14" />
              <span>{{ isSyncingSheet ? 'Envoi...' : 'Sync Google Sheet' }}</span>
            </button>
            <button
              type="button"
              class="btn btn-secondary btn-sm"
              @click="openCmConfigModal"
              title="Paramétrer les règles de la commission Gestionnaire de Communauté"
            >
              <Sliders :size="14" />
              <span>Règles Commission CM</span>
            </button>
          </div>
        </div>

        <!-- Waterfall Formula Grid -->
        <div class="af-waterfall-grid">
          <div class="af-card step-marge">
            <div class="af-step-label">1. MARGE NETTE VENTES</div>
            <div class="af-step-val money text-emerald">+ {{ formatAriary(data?.kpis?.marge_nette || 0) }}</div>
            <div class="af-step-sub text-muted">Bénéfice brut (CA - Achats)</div>
          </div>

          <div class="af-operator" title="Moins commission Gestionnaire">
            <Minus :size="16" class="text-secondary" />
          </div>

          <div class="af-card">
            <div class="af-step-label">2. COMMISSION GESTIONNAIRE</div>
            <div class="af-step-val money text-secondary">- {{ formatAriary(data?.commission_cm?.commission_due || 0) }}</div>
            <div class="af-step-sub text-muted">
              {{ formatNumber(data?.commission_cm?.nb_ventes || 0) }} vente(s) · {{ data?.commission_cm?.config?.taux_commission || 20 }}% marge
            </div>
          </div>

          <template v-if="hasMediaBuyerCommission">
            <div class="af-operator" title="Moins commission media buyer">
              <Minus :size="16" class="text-amber" />
            </div>

            <div class="af-card step-mb">
              <div class="af-step-label">3. COMMISSION MEDIA BUYER</div>
              <div class="af-step-val money text-amber">- {{ formatAriary(data?.commission_media_buyer?.commission_due || 0) }}</div>
              <div class="af-step-sub text-muted">Historique Media Buyer</div>
            </div>
          </template>

          <div class="af-operator" title="Égale le revenu net admin">
            <Equal :size="16" class="text-primary" />
          </div>

          <div class="af-card step-net">
            <div class="af-step-label">{{ hasMediaBuyerCommission ? '4.' : '3.' }} REVENU NET ADMINISTRATEUR</div>
            <div class="af-step-val money text-emerald">= {{ formatAriary(data?.admin_finance?.revenu_net ?? data?.kpis?.revenu_net ?? 0) }}</div>
            <div class="af-step-sub">
              <span class="badge badge-success" v-if="(data?.admin_finance?.revenu_net ?? data?.kpis?.revenu_net ?? 0) >= 0">
                Rentabilité : {{ data?.admin_finance?.taux_revenu_net || 0 }}% du CA
              </span>
              <span class="badge badge-warning" v-else>
                Déficit net sur la période
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- SECTION DÉTAIL DES VENTES & COMMISSIONS GESTIONNAIRE DE COMMUNAUTÉ -->
      <div class="card cm-sales-section animate-fade" v-if="isCommunityManager || (isSuperAdmin && data?.commission_cm)">
        <div class="cm-section-header">
          <div class="cm-header-title-wrap">
            <div class="cm-icon-badge">
              <Award :size="18" />
            </div>
            <div>
              <div class="cm-title-row">
                <h3 class="cm-title">Détail des Ventes &amp; Commissions Gestionnaire</h3>
                <span class="badge badge-primary">
                  <template v-if="(data?.commission_cm?.applied_rules?.length || 0) > 1">
                    {{ data.commission_cm.applied_rules.length }} règles appliquées
                  </template>
                  <template v-else>
                    {{ data?.commission_cm?.config?.taux_commission || 20 }}% sur la marge
                  </template>
                </span>
              </div>
              <p class="text-xs text-muted">
                <template v-if="data?.commission_cm?.config">
                  Règle actuelle : <strong>{{ data.commission_cm.config.nom || 'Gestionnaire' }}</strong> ·
                  Canaux : {{ (data.commission_cm.config.provenances || []).map(p => p.label).join(', ') || 'Tous les canaux' }}
                  ({{ formatCmPeriod(data.commission_cm.config.date_debut, data.commission_cm.config.date_fin) }})
                </template>
                <template v-else>
                  Aucune règle CM configurée.
                </template>
              </p>
            </div>
          </div>
          <div class="cm-header-actions" v-if="isSuperAdmin">
            <button type="button" class="btn btn-secondary btn-sm" @click="openCmConfigModal">
              <Sliders :size="14" />
              <span>Règles &amp; Historique CM</span>
            </button>
          </div>
        </div>

        <div v-if="(data?.commission_cm?.applied_rules?.length || 0) > 1" class="cm-applied-rules-strip">
          <div v-for="ar in data.commission_cm.applied_rules" :key="ar.id" class="cm-applied-rule-chip">
            <div class="cm-ar-top">
              <span class="cm-ar-name">{{ ar.nom }}</span>
              <span class="badge badge-primary">{{ ar.taux_commission }}%</span>
            </div>
            <div class="cm-ar-period text-xs text-muted">
              {{ formatCmPeriod(ar.date_debut, ar.date_fin) }}
            </div>
            <div class="cm-ar-stats">
              <span class="text-xs text-muted">{{ formatNumber(ar.nb_ventes) }} vente(s)</span>
              <span class="money font-bold text-primary">{{ formatAriary(ar.commission_due) }}</span>
            </div>
          </div>
        </div>

        <div v-if="data?.commission_cm?.details?.length" class="table-container">
          <table class="data-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Client</th>
                <th>Canal</th>
                <th>Produit</th>
                <th v-if="(data?.commission_cm?.rules?.length || 0) > 1">Règle CM</th>
                <th class="text-center">Qté</th>
                <th class="text-right">Prix vente</th>
                <th class="text-right">Marge brute</th>
                <th class="text-right">Commission</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="l in data.commission_cm.details" :key="l.id">
                <td class="text-xs text-muted tabular-nums">{{ l.date }}</td>
                <td class="font-medium">{{ l.client }}</td>
                <td>
                  <span class="badge" :style="getProvenanceBadgeInlineStyle(l.provenance)">
                    {{ l.provenance }}
                  </span>
                </td>
                <td>{{ l.produit }}</td>
                <td v-if="(data?.commission_cm?.rules?.length || 0) > 1" class="text-xs">
                  <span class="badge badge-neutral">{{ l.rule_nom || 'CM' }} ({{ l.taux }}%)</span>
                </td>
                <td class="text-center tabular-nums">{{ formatNumber(l.quantite) }}</td>
                <td class="text-right money">{{ formatAriary(l.prix_unitaire * l.quantite) }}</td>
                <td class="text-right money text-emerald">+ {{ formatAriary(l.marge) }}</td>
                <td class="text-right money font-bold text-primary">
                  + {{ formatAriary(l.commission) }}
                  <span v-if="(data?.commission_cm?.rules?.length || 0) <= 1" class="text-xs text-muted">({{ l.taux ?? data?.commission_cm?.taux ?? 20 }}%)</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-else class="text-center text-muted text-sm py-4">
          Aucune vente éligible enregistrée sur cette période pour la commission gestionnaire.
        </div>
      </div>

      <!-- SECTION DÉTAILLÉE COMMISSION MEDIA BUYER -->
      <div class="card media-buyer-section" v-if="(isSuperAdmin || isMediaBuyer) && data?.commission_media_buyer">
        <div class="mb-section-header">
          <div class="mb-header-title-wrap">
            <div class="mb-icon-badge">
              <Megaphone :size="18" />
            </div>
            <div>
              <div class="mb-title-row">
                <h3 class="mb-title">Suivi Commission Media Buyer</h3>
                <div class="provenance-tags">
                  <span class="prov-tag-label">Provenances éligibles :</span>
                  <span
                    v-for="prov in (data?.commission_media_buyer?.config?.provenances || [])"
                    :key="prov.id"
                    class="badge badge-primary"
                  >
                    <Globe :size="11" />
                    <span>{{ prov.label }}</span>
                  </span>
                  <span v-if="!data?.commission_media_buyer?.config?.provenances?.length" class="text-xs text-muted">
                    Aucune configurée
                  </span>
                </div>
              </div>
              <p class="text-xs text-muted">
                Règles :
                <strong class="text-primary">{{ data?.commission_media_buyer?.config?.regle_ca || 10 }}% sur le CA</strong> pour les ventes à marge &gt; {{ data?.commission_media_buyer?.config?.seuil_marge || 40 }}% ·
                <strong class="text-emerald">{{ data?.commission_media_buyer?.config?.regle_benefice || 30 }}% sur le bénéfice</strong> pour les ventes à marge &le; {{ data?.commission_media_buyer?.config?.seuil_marge || 40 }}%
              </p>
            </div>
          </div>
          <button
            v-if="isSuperAdmin"
            @click="openCommissionConfigModal"
            class="btn btn-secondary btn-sm"
            title="Modifier les taux, le coût publicitaire et les provenances"
          >
            <Sliders :size="14" />
            <span>Configurer règles</span>
          </button>
        </div>

        <div class="mb-content-grid">
          <div class="mb-box">
            <div class="mb-box-header">
              <span class="mb-box-title">Amortissement du coût publicitaire</span>
              <span
                :class="data?.commission_media_buyer?.statut?.seuil_atteint ? 'badge badge-success' : 'badge badge-warning'"
              >
                <CheckCircle2 v-if="data?.commission_media_buyer?.statut?.seuil_atteint" :size="12" />
                <Clock v-else :size="12" />
                <span>{{ data?.commission_media_buyer?.statut?.seuil_atteint ? 'Rentabilisé' : 'Amortissement en cours' }}</span>
              </span>
            </div>

            <div class="mb-progress-block">
              <div class="mb-progress-info">
                <span class="text-sm">
                  Généré ({{ data?.commission_media_buyer?.statut?.base_recouvrement_label }}) :
                  <strong class="money text-primary">{{ formatAriary(data?.commission_media_buyer?.statut?.recouvrement_actuel || 0) }}</strong>
                </span>
                <span class="text-sm">
                  Coût pub :
                  <strong class="money">{{ formatAriary(data?.commission_media_buyer?.statut?.cout_pub || 0) }}</strong>
                </span>
              </div>
              <div class="progress-bar-track">
                <div
                  class="progress-bar-fill"
                  :style="{ width: `${data?.commission_media_buyer?.statut?.progression_recouvrement || 0}%` }"
                  :class="{ 'fill-complete': data?.commission_media_buyer?.statut?.seuil_atteint }"
                ></div>
              </div>
              <div class="mb-progress-footer">
                <span>Progression : <strong class="tabular-nums">{{ data?.commission_media_buyer?.statut?.progression_recouvrement || 0 }}%</strong></span>
                <span v-if="!data?.commission_media_buyer?.statut?.seuil_atteint" class="text-amber">
                  Reste à amortir : <strong class="money">{{ formatAriary(data?.commission_media_buyer?.statut?.reste_a_recouvrir || 0) }}</strong>
                </span>
                <span v-else class="text-emerald">
                  Seuil dépassé de <span class="money">{{ formatAriary((data?.commission_media_buyer?.statut?.recouvrement_actuel || 0) - (data?.commission_media_buyer?.statut?.cout_pub || 0)) }}</span>
                </span>
              </div>
            </div>

            <div class="mb-notice" :class="data?.commission_media_buyer?.statut?.seuil_atteint ? 'notice-success' : 'notice-warning'">
              <CheckCircle2 v-if="data?.commission_media_buyer?.statut?.seuil_atteint" :size="15" class="flex-shrink-0" />
              <AlertTriangle v-else :size="15" class="flex-shrink-0" />
              <div v-if="data?.commission_media_buyer?.statut?.seuil_atteint">
                <strong>Compteur actif :</strong> Le coût de publicité a été intégralement remboursé. Les commissions sont calculées sur les ventes excédentaires (<strong class="money">{{ formatAriary(data?.commission_media_buyer?.commission_due || 0) }}</strong> débloqués).
              </div>
              <div v-else>
                <strong>Compteur bloqué à 0 Ar :</strong> Le coût publicitaire de
                <strong class="money">{{ formatAriary(data?.commission_media_buyer?.statut?.cout_pub || 0) }}</strong> doit d'abord être totalement remboursé.
              </div>
            </div>
          </div>

          <div class="mb-box">
            <div class="mb-box-header">
              <span class="mb-box-title">Commissions sur les ventes excédentaires</span>
              <span class="text-xs text-muted">
                {{ formatNumber(data?.commission_media_buyer?.nb_articles_eligible || 0) }} article(s) éligible(s)
              </span>
            </div>

            <div class="rules-cards-stack">
              <div class="rule-detail-card">
                <div class="rule-card-top">
                  <span class="badge badge-primary">Produits marge &gt; {{ data?.commission_media_buyer?.config?.seuil_marge || 40 }}%</span>
                  <span class="rule-pct">{{ data?.commission_media_buyer?.config?.regle_ca || 10 }}% sur CA excédentaire</span>
                </div>
                <div class="rule-card-body">
                  <div class="rule-stat">
                    <span class="lbl">CA commissionné :</span>
                    <span class="money">{{ formatAriary(data?.commission_media_buyer?.details?.marge_haute?.base_ca || 0) }}</span>
                  </div>
                  <div class="rule-stat">
                    <span class="lbl">Commission :</span>
                    <span class="money text-primary font-bold">+{{ formatAriary(data?.commission_media_buyer?.details?.marge_haute?.commission || 0) }}</span>
                  </div>
                </div>
              </div>

              <div class="rule-detail-card">
                <div class="rule-card-top">
                  <span class="badge badge-success">Produits marge &le; {{ data?.commission_media_buyer?.config?.seuil_marge || 40 }}%</span>
                  <span class="rule-pct">{{ data?.commission_media_buyer?.config?.regle_benefice || 30 }}% sur Bénéfice excédentaire</span>
                </div>
                <div class="rule-card-body">
                  <div class="rule-stat">
                    <span class="lbl">Bénéfice commissionné :</span>
                    <span class="money">{{ formatAriary(data?.commission_media_buyer?.details?.marge_basse?.base_benefice || 0) }}</span>
                  </div>
                  <div class="rule-stat">
                    <span class="lbl">Commission :</span>
                    <span class="money text-emerald font-bold">+{{ formatAriary(data?.commission_media_buyer?.details?.marge_basse?.commission || 0) }}</span>
                  </div>
                </div>
              </div>

              <div class="rule-total-bar">
                <span class="total-lbl">Commission Media Buyer débloquée :</span>
                <span class="total-val money" :class="data?.commission_media_buyer?.statut?.seuil_atteint ? 'text-amber' : 'text-muted-strikethrough'">
                  {{ formatAriary(data?.commission_media_buyer?.commission_due || 0) }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </template>

    <!-- ================================================================
         ROW 3 — CHARTS IMMEDIATELY ABOVE THE FOLD (1.75fr 1fr, 290px)
         ================================================================ -->
    <div class="charts-grid">
      <!-- Left: Évolution des Ventes -->
      <div class="card chart-card">
        <div class="chart-header">
          <div>
            <h3>Évolution des Ventes</h3>
            <span class="text-muted text-xs">Volume de ventes par date</span>
          </div>
          <span v-if="salesChartData.labels.length && !(loading && !hasLoadedOnce)" class="badge badge-neutral tabular-nums">
            {{ formatNumber(salesChartData.labels.length) }} j
          </span>
        </div>
        <div v-if="loading && !hasLoadedOnce" class="chart-skeleton">
          <span class="skeleton-bar chart-skel-area"></span>
        </div>
        <div v-else-if="salesChartData.labels.length" class="chart-container">
          <Line :data="salesChartData" :options="lineChartOptions" />
        </div>
        <div v-else class="chart-empty">
          <p>Aucune donnée de vente pour ces critères.</p>
        </div>
      </div>

      <!-- Right: Répartition par règlement (Slim Doughnut + Custom HTML Side Legend) -->
      <div class="card chart-card">
        <div class="chart-header">
          <div>
            <h3>Répartition par règlement</h3>
            <span class="text-muted text-xs">Ventilation des encaissements</span>
          </div>
        </div>
        <div v-if="loading && !hasLoadedOnce" class="chart-skeleton">
          <span class="skeleton-bar chart-skel-area"></span>
        </div>
        <div v-else-if="paymentBreakdown.length" class="doughnut-layout">
          <div class="doughnut-canvas-wrap">
            <Doughnut :data="paymentChartData" :options="doughnutChartOptions" />
            <div class="doughnut-center">
              <span class="doughnut-center-val tabular-nums">{{ formatNumber(paymentTotalCount) }}</span>
              <span class="doughnut-center-lbl">ventes</span>
            </div>
          </div>
          <ul class="payment-legend-list" aria-label="Légende des règlements">
            <li v-for="item in paymentBreakdown" :key="item.label" class="payment-legend-item">
              <span class="legend-dot" :style="{ backgroundColor: item.color }"></span>
              <span class="legend-name" :title="item.label">{{ item.label }}</span>
              <span class="legend-count tabular-nums">{{ formatNumber(item.count) }}</span>
              <span class="legend-pct tabular-nums">{{ item.pct }}%</span>
            </li>
          </ul>
        </div>
        <div v-else class="chart-empty">
          <p>Aucune transaction enregistrée.</p>
        </div>
      </div>
    </div>

    <!-- ================================================================
         ROW 4 — BOTTOM 2-COLUMN OPERATIONAL GRID (1fr 1fr)
         ================================================================ -->
    <div class="bottom-grid">
      <!-- Left: Top Produits with 4px progress bars -->
      <div class="card op-card">
        <div class="op-card-header">
          <div class="title-with-icon">
            <Package :size="16" class="text-primary" />
            <h3>Top Produits</h3>
            <span class="badge badge-neutral tabular-nums">{{ formatNumber(sortedFilteredProducts.length) }}</span>
          </div>

          <div class="table-tools-row">
            <div class="table-search-box">
              <Search :size="13" class="search-ic text-muted" />
              <input
                id="dash-product-search"
                name="product_search"
                v-model="productSearch"
                type="text"
                placeholder="Filtrer..."
                aria-label="Filtrer les produits"
                class="table-search-input"
              />
              <button
                v-if="productSearch"
                type="button"
                @click="productSearch = ''"
                class="btn-clear-search-sm"
                aria-label="Effacer la recherche produit"
              >
                <X :size="12" />
              </button>
            </div>
            <div class="top-prod-sort-btns" role="group" aria-label="Trier les produits">
              <button
                type="button"
                class="btn-sort-pill"
                :class="{ active: topProdSort === 'ca' }"
                @click="topProdSort = 'ca'"
                title="Trier par chiffre d'affaires"
              >
                Par CA
              </button>
              <button
                type="button"
                class="btn-sort-pill"
                :class="{ active: topProdSort === 'qty' }"
                @click="topProdSort = 'qty'"
                title="Trier par quantité vendue"
              >
                Par Qté
              </button>
            </div>
          </div>
        </div>

        <div v-if="loading && !hasLoadedOnce" class="list-skeleton">
          <span v-for="n in 5" :key="'ps-' + n" class="skeleton-bar list-skel-row"></span>
        </div>
        <div v-else-if="sortedFilteredProducts.length" class="top-products-list">
          <div
            v-for="(prod, idx) in sortedFilteredProducts.slice(0, 6)"
            :key="prod.produit__id ?? idx"
            class="product-item"
          >
            <div class="prod-rank tabular-nums" :class="{ 'prod-rank-top': idx < 3 }">{{ idx + 1 }}</div>
            <div class="prod-main">
              <div class="prod-line-top">
                <span class="prod-name" :title="prod.produit__nom">{{ prod.produit__nom }}</span>
                <span v-if="topProdSort === 'ca'" class="prod-metric money text-main">{{ formatAriary(prod.total_ca) }}</span>
                <span v-else class="prod-metric tabular-nums text-emerald">{{ formatNumber(prod.total_quantite) }} vendus</span>
              </div>
              <div class="prod-progress-track">
                <div
                  class="prod-progress-fill"
                  :style="{ width: `${getProductBarWidth(prod)}%` }"
                ></div>
              </div>
              <div class="prod-line-meta">
                <span v-if="topProdSort === 'ca'" class="tabular-nums">{{ formatNumber(prod.total_quantite) }} vendus</span>
                <span v-else class="money">{{ formatAriary(prod.total_ca) }}</span>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="empty-inline">
          {{ productSearch ? `Aucun produit trouvé pour "${productSearch}".` : 'Aucun produit vendu pour ces critères.' }}
        </div>
      </div>

      <!-- Right (SOLO_MODE): Dernières Ventes -->
      <div v-if="SOLO_MODE" class="card op-card">
        <div class="op-card-header">
          <div class="title-with-icon">
            <Receipt :size="16" class="text-primary" />
            <h3>Dernières Ventes</h3>
          </div>
          <router-link to="/ventes" class="see-all-link">
            <span>Voir tout</span>
            <ArrowRight :size="13" />
          </router-link>
        </div>

        <div v-if="loadingRecent && !hasLoadedRecentOnce" class="list-skeleton">
          <span v-for="n in 5" :key="'rs-' + n" class="skeleton-bar list-skel-row"></span>
        </div>
        <div v-else-if="recentSales.length" class="recent-sales-list">
          <div v-for="sale in recentSales" :key="sale.id" class="recent-sale-row">
            <div class="rs-left">
              <span class="rs-date tabular-nums">{{ formatShortDate(sale.date) }}</span>
              <span class="rs-client" :title="sale.client?.nom || 'Client'">
                {{ sale.client?.nom || 'Client inconnu' }}
              </span>
            </div>
            <div class="rs-right">
              <span v-if="sale.methode_paiement?.label" class="badge badge-neutral rs-pay-pill">
                {{ sale.methode_paiement.label }}
              </span>
              <span class="money rs-amount">{{ formatAriary(sale.total) }}</span>
            </div>
          </div>
        </div>
        <div v-else class="empty-inline">
          Aucune vente récente enregistrée.
        </div>
      </div>

      <!-- Right (!SOLO_MODE): Classement des Vendeurs -->
      <div v-else class="card op-card">
        <div class="op-card-header">
          <div class="title-with-icon">
            <Award :size="16" class="text-amber" />
            <h3>Classement des Vendeurs</h3>
            <span class="badge badge-neutral tabular-nums">{{ formatNumber(filteredSellers.length) }}</span>
          </div>

          <div class="table-tools-row">
            <div class="table-search-box">
              <Search :size="13" class="search-ic text-muted" />
              <input
                id="dash-seller-search"
                name="seller_search"
                v-model="sellerSearch"
                type="text"
                placeholder="Rechercher vendeur..."
                aria-label="Rechercher un vendeur"
                class="table-search-input"
              />
              <button
                v-if="sellerSearch"
                type="button"
                @click="sellerSearch = ''"
                class="btn-clear-search-sm"
                aria-label="Effacer la recherche vendeur"
              >
                <X :size="12" />
              </button>
            </div>
          </div>
        </div>

        <div class="table-container">
          <table class="data-table">
            <thead>
              <tr>
                <th class="cursor-pointer" @click="toggleSellerSort('rank')">
                  <div class="th-sort-wrap">
                    <span>Rang</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="cursor-pointer" @click="toggleSellerSort('name')">
                  <div class="th-sort-wrap">
                    <span>Vendeur / Affilié</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="cursor-pointer" @click="toggleSellerSort('ca')">
                  <div class="th-sort-wrap">
                    <span>CA</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="cursor-pointer" @click="toggleSellerSort('sales')">
                  <div class="th-sort-wrap">
                    <span>Ventes</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="cursor-pointer" @click="toggleSellerSort('points')">
                  <div class="th-sort-wrap">
                    <span>Habilitation</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(vendeur, idx) in sortedFilteredSellers" :key="vendeur.id">
                <td>
                  <span class="rank-pill tabular-nums" :class="'rank-' + (vendeur.originalRank || idx + 1)">#{{ vendeur.originalRank || idx + 1 }}</span>
                </td>
                <td>
                  <div class="font-bold">{{ vendeur.nom_complet }}</div>
                  <div class="text-xs text-muted">{{ vendeur.email }}</div>
                </td>
                <td>
                  <span class="money font-bold text-emerald">{{ formatAriary(vendeur.chiffre_affaires) }}</span>
                </td>
                <td class="tabular-nums">{{ formatNumber(vendeur.nombre_ventes) }}</td>
                <td>
                  <span class="badge" :class="vendeur.points >= 50 ? 'badge-primary' : 'badge-neutral'">
                    {{ vendeur.role }} ({{ formatNumber(vendeur.points) }} pts)
                  </span>
                </td>
                <td class="text-right">
                  <router-link
                    :to="'/ventes?vendeur=' + vendeur.id"
                    class="btn btn-secondary btn-xs"
                    title="Voir les ventes de ce vendeur"
                  >
                    <span>Ventes</span>
                    <ArrowRight :size="12" />
                  </router-link>
                </td>
              </tr>
              <tr v-if="!sortedFilteredSellers.length">
                <td colspan="6" class="text-center py-4 text-muted">
                  {{ sellerSearch ? `Aucun vendeur trouvé pour "${sellerSearch}".` : 'Aucun vendeur trouvé.' }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- ================================================================
         MODAL: CONFIGURATION COMMISSION MEDIA BUYER (!SOLO_MODE)
         ================================================================ -->
    <BaseModal
      v-if="!SOLO_MODE && isSuperAdmin"
      v-model="showConfigModal"
      title="Configuration Commission Media Buyer"
      subtitle="Définissez le budget publicitaire, les taux et les provenances éligibles."
      size="md"
    >
      <form id="mb-config-form" @submit.prevent="saveCommissionConfig" class="modal-form-stack">
        <div class="form-group mb-0">
          <label for="mb-cout-pub" class="form-label">Coût publicité / Budget publicitaire (Ar)</label>
          <input
            id="mb-cout-pub"
            name="cout_pub"
            v-model.number="configForm.cout_pub"
            type="number"
            step="any"
            min="0"
            class="form-input"
            placeholder="Ex: 500000"
            required
          />
          <span class="form-hint">
            Le compteur de commission démarre uniquement une fois ce montant rentabilisé.
          </span>
        </div>

        <div class="form-row-2">
          <div class="form-group mb-0">
            <label for="mb-regle-ca" class="form-label">Taux com sur CA si marge &gt; seuil (%)</label>
            <input
              id="mb-regle-ca"
              name="regle_ca"
              v-model.number="configForm.regle_ca"
              type="number"
              step="0.1"
              min="0"
              max="100"
              class="form-input"
              required
            />
            <span class="form-hint">Par défaut : 10%</span>
          </div>
          <div class="form-group mb-0">
            <label for="mb-regle-benefice" class="form-label">Taux com sur Bénéfice si marge &le; seuil (%)</label>
            <input
              id="mb-regle-benefice"
              name="regle_benefice"
              v-model.number="configForm.regle_benefice"
              type="number"
              step="0.1"
              min="0"
              max="100"
              class="form-input"
              required
            />
            <span class="form-hint">Par défaut : 30%</span>
          </div>
        </div>

        <div class="form-row-2">
          <div class="form-group mb-0">
            <label for="mb-seuil-marge" class="form-label">Seuil de marge bénéficiaire (%)</label>
            <input
              id="mb-seuil-marge"
              name="seuil_marge"
              v-model.number="configForm.seuil_marge"
              type="number"
              step="0.1"
              min="0"
              max="100"
              class="form-input"
              required
            />
            <span class="form-hint">Strictement supérieur (défaut : 40%)</span>
          </div>
          <div class="form-group mb-0">
            <label for="mb-base-recouvrement" class="form-label">Base de rentabilisation du coût pub</label>
            <select id="mb-base-recouvrement" name="base_recouvrement" v-model="configForm.base_recouvrement" class="form-select">
              <option value="benefice">Bénéfice brut (Recommandé)</option>
              <option value="ca">Chiffre d'affaires</option>
            </select>
            <span class="form-hint">Montant servant à amortir le coût pub</span>
          </div>
        </div>

        <div class="form-group mb-0">
          <span class="form-label">Provenances éligibles aux commissions</span>
          <div class="provenances-checkbox-grid">
            <label
              v-for="prov in provenancesList"
              :key="prov.id"
              :for="'mb-prov-' + prov.id"
              class="prov-checkbox-label"
            >
              <input
                :id="'mb-prov-' + prov.id"
                name="mb_provenances"
                type="checkbox"
                :value="prov.id"
                v-model="configForm.provenances"
              />
              <span>{{ prov.label }}</span>
            </label>
          </div>
          <span class="form-hint">Seules les ventes issues de ces provenances génèrent des commissions.</span>
        </div>

        <div v-if="configError" class="alert-danger-box">
          {{ configError }}
        </div>
      </form>

      <template #footer>
        <button @click="showConfigModal = false" type="button" class="btn btn-secondary">
          Annuler
        </button>
        <button type="submit" form="mb-config-form" class="btn btn-primary" :disabled="savingConfig">
          <span v-if="savingConfig">Enregistrement...</span>
          <span v-else>Enregistrer les paramètres</span>
        </button>
      </template>
    </BaseModal>

    <!-- ================================================================
         MODAL: CONFIGURATION & HISTORIQUE COMMISSION CM (!SOLO_MODE)
         ================================================================ -->
    <BaseModal
      v-if="!SOLO_MODE && isSuperAdmin"
      v-model="showCmConfigModal"
      title="Règles &amp; Historique Commission CM"
      subtitle="Gérez les règles successives du Gestionnaire de Communauté sans perdre l'historique."
      size="lg"
    >
      <div class="cm-modal-stack">
        <!-- Historique des règles -->
        <div class="cm-rules-history-section">
          <div class="cm-rules-history-header">
            <div class="flex items-center gap-2">
              <History :size="15" class="text-primary" />
              <span class="font-semibold text-sm">Historique des règles ({{ cmRulesList.length }})</span>
            </div>
            <button type="button" class="btn btn-primary btn-xs" @click="startNewCmRule">
              <Plus :size="13" />
              <span>Nouvelle règle CM</span>
            </button>
          </div>

          <div v-if="loadingCmRules" class="text-xs text-muted py-4 text-center">
            Chargement des règles...
          </div>
          <div v-else-if="cmRulesList.length === 0" class="text-xs text-muted py-4 text-center">
            Aucune règle CM enregistrée. Créez-en une ci-dessous.
          </div>
          <div v-else class="cm-rules-list">
            <div
              v-for="rule in cmRulesList"
              :key="rule.id"
              class="cm-rule-item"
              :class="{ 'is-selected': editingCmRuleId === rule.id, 'is-inactive': !rule.is_active }"
            >
              <div class="cm-rule-item-main" @click="editCmRule(rule)">
                <div class="cm-rule-item-top">
                  <span class="cm-rule-name">{{ rule.nom || `Règle CM #${rule.id}` }}</span>
                  <span class="badge" :class="getCmRuleStatus(rule).badgeClass">
                    {{ getCmRuleStatus(rule).label }}
                  </span>
                  <span class="badge badge-primary tabular-nums">{{ rule.taux_commission }}%</span>
                </div>
                <div class="cm-rule-item-meta text-xs text-muted">
                  <span>{{ formatCmPeriod(rule.date_debut, rule.date_fin) }}</span>
                  <span>·</span>
                  <span>{{ getRuleProvenancesLabel(rule) }}</span>
                </div>
              </div>
              <div class="cm-rule-item-actions">
                <button
                  type="button"
                  class="btn-icon"
                  title="Modifier cette règle"
                  aria-label="Modifier cette règle"
                  @click="editCmRule(rule)"
                >
                  <Pencil :size="13" />
                </button>
                <button
                  type="button"
                  class="btn-icon btn-icon-danger"
                  title="Supprimer cette règle"
                  aria-label="Supprimer cette règle"
                  :disabled="deletingCmRuleId === rule.id"
                  @click="deleteCmRule(rule)"
                >
                  <Trash2 :size="13" />
                </button>
              </div>
            </div>
          </div>
        </div>

        <hr class="cm-modal-divider" />

        <!-- Formulaire Création / Édition -->
        <form id="cm-config-form" @submit.prevent="saveCmConfig" class="modal-form-stack">
          <div class="cm-form-mode-banner">
            <span class="font-semibold text-sm">
              {{ editingCmRuleId ? `Modifier : ${cmConfigForm.nom || 'Règle #' + editingCmRuleId}` : 'Ajouter une nouvelle règle CM' }}
            </span>
            <span class="text-xs text-muted">
              {{ editingCmRuleId ? 'Pour clôturer cet ancien CM, renseignez une date de fin.' : "Les anciennes règles restent conservées dans l'historique." }}
            </span>
          </div>

          <div class="form-row-2">
            <div class="form-group mb-0">
              <label for="cm-nom" class="form-label">Nom / Libellé du CM</label>
              <input
                id="cm-nom"
                name="cm_nom"
                v-model="cmConfigForm.nom"
                type="text"
                class="form-input"
                placeholder="Ex: CM 1 - Sarah"
              />
              <span class="form-hint">Identifie chaque CM dans l'historique</span>
            </div>

            <div class="form-group mb-0">
              <label for="cm-taux" class="form-label">Taux de commission sur marge (%)</label>
              <input
                id="cm-taux"
                name="cm_taux_commission"
                v-model.number="cmConfigForm.taux_commission"
                type="number"
                step="0.1"
                min="0"
                max="100"
                class="form-input"
                placeholder="20"
                required
              />
              <span class="form-hint">Par défaut : 20% du bénéfice brut</span>
            </div>
          </div>

          <div class="form-row-2">
            <div class="form-group mb-0">
              <label for="cm-date-debut" class="form-label">Date de début (à partir du)</label>
              <input
                id="cm-date-debut"
                name="cm_date_debut"
                v-model="cmConfigForm.date_debut"
                type="date"
                class="form-input"
                required
              />
              <span class="form-hint">Ventes prises en compte dès cette date incluse</span>
            </div>

            <div class="form-group mb-0">
              <div class="flex items-center justify-between">
                <label for="cm-date-fin" class="form-label">Date de fin (jusqu'au)</label>
                <button
                  v-if="cmConfigForm.date_fin"
                  type="button"
                  class="btn-link-xs"
                  @click="cmConfigForm.date_fin = ''"
                >
                  Retirer la fin
                </button>
              </div>
              <input
                id="cm-date-fin"
                name="cm_date_fin"
                v-model="cmConfigForm.date_fin"
                type="date"
                :min="cmConfigForm.date_debut || undefined"
                class="form-input"
              />
              <span class="form-hint">Optionnel — laisser vide si toujours en cours</span>
            </div>
          </div>

          <div class="form-group mb-0">
            <span class="form-label">Canaux d'acquisition / Provenances éligibles</span>
            <div class="provenances-checkbox-grid">
              <label
                v-for="prov in provenancesList"
                :key="prov.id"
                :for="'cm-prov-' + prov.id"
                class="prov-checkbox-label"
              >
                <input
                  :id="'cm-prov-' + prov.id"
                  name="cm_provenances"
                  type="checkbox"
                  :value="prov.id"
                  v-model="cmConfigForm.provenances"
                />
                <span>{{ prov.label }}</span>
              </label>
            </div>
            <span class="form-hint">Aucun coché = tous les canaux.</span>
          </div>

          <div class="form-row-2">
            <div class="form-group mb-0">
              <label for="cm-notes" class="form-label">Notes / Instructions</label>
              <input
                id="cm-notes"
                name="cm_notes"
                v-model="cmConfigForm.notes"
                type="text"
                class="form-input"
                placeholder="Ex: Commission 20% sur la marge Facebook/WhatsApp"
              />
            </div>

            <div class="form-group mb-0 cm-active-toggle-group">
              <span class="form-label">Statut</span>
              <label for="cm-is-active" class="cm-active-checkbox">
                <input id="cm-is-active" name="cm_is_active" type="checkbox" v-model="cmConfigForm.is_active" />
                <span>Règle active (prise en compte)</span>
              </label>
            </div>
          </div>

          <div v-if="cmConfigError" class="alert-danger-box">
            {{ cmConfigError }}
          </div>

          <div v-if="cmConfigSuccess" class="alert-success-box">
            {{ cmConfigSuccess }}
          </div>
        </form>
      </div>

      <template #footer>
        <button @click="showCmConfigModal = false" type="button" class="btn btn-secondary">
          Fermer
        </button>
        <button type="submit" form="cm-config-form" class="btn btn-primary" :disabled="savingCmConfig">
          <span v-if="savingCmConfig">Enregistrement...</span>
          <span v-else>{{ editingCmRuleId ? 'Enregistrer les modifications' : 'Ajouter cette règle' }}</span>
        </button>
      </template>
    </BaseModal>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import {
  DollarSign,
  TrendingUp,
  ShoppingCart,
  RefreshCw,
  Package,
  Award,
  Users,
  Zap,
  Calendar,
  CreditCard,
  RotateCcw,
  User,
  Globe,
  Target,
  Megaphone,
  Sliders,
  Check,
  X,
  ArrowUpDown,
  ArrowRight,
  Search,
  Receipt,
  Wallet,
  Minus,
  Equal,
  FileSpreadsheet,
  Plus,
  Pencil,
  Trash2,
  History,
  Layers,
  CheckCircle2,
  Clock,
  AlertTriangle,
} from '@lucide/vue'
import {
  Chart as ChartJS,
  Title,
  Tooltip,
  Legend,
  Filler,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
} from 'chart.js'
import { Line, Doughnut } from 'vue-chartjs'
import apiClient from '../api/client'
import { SOLO_MODE } from '../config'
import { formatAriary, formatNumber } from '../utils/formatters'
import { useToast } from '../composables/useToast'
import { useAuth } from '../composables/useAuth'
import { useTheme } from '../composables/useTheme'
import BaseModal from '../components/BaseModal.vue'
import MultiSelectDropdown from '../components/MultiSelectDropdown.vue'
import SearchableSelect from '../components/SearchableSelect.vue'
import { getProvenanceStyle } from '../utils/provenanceHelper'

// Register Chart.js elements including Filler for soft area fill
ChartJS.register(
  Title,
  Tooltip,
  Legend,
  Filler,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement
)

const PAYMENT_PALETTE = [
  '#0EA5E9',
  '#10B981',
  '#F59E0B',
  '#64748B',
  '#F43F5E',
  '#38BDF8',
  '#94A3B8',
]

const toast = useToast()
const { user, isSuperAdmin, isMediaBuyer, isCommunityManager } = useAuth()
const { isLight } = useTheme()

const loading = ref(false)
const hasLoadedOnce = ref(false)
const loadingRecent = ref(false)
const hasLoadedRecentOnce = ref(false)
const recentSales = ref([])

const vendorsList = ref([])
const paymentMethods = ref([])
const clientsList = ref([])
const provenancesList = ref([])

const filters = ref({
  vendeur: '',
  periode: 'all',
  date_debut: '',
  date_fin: '',
  methodes_paiement: [],
  client: '',
  provenances: [],
})

// Search & Sort state
const sellerSearch = ref('')
const sellerSortField = ref('rank')
const sellerSortDir = ref('asc')

const productSearch = ref('')
const topProdSort = ref('ca')

const data = ref({
  kpis: { chiffre_affaires: 0, marge_nette: 0, nombre_ventes: 0, total_remises: 0, commission_cm: 0, commission_media_buyer: 0, revenu_net: 0 },
  admin_finance: null,
  commission_cm: null,
  commission_media_buyer: null,
  revenu_net: 0,
  evolution_ventes: [],
  repartition_paiements: [],
  top_produits: [],
  classement_vendeurs: []
})

// Derived Solo KPI metrics
const totalRevenue = computed(() => Number(data.value?.kpis?.chiffre_affaires) || 0)
const totalDiscounts = computed(() => Number(data.value?.kpis?.total_remises) || 0)
const netMargin = computed(() => Number(data.value?.kpis?.marge_nette) || 0)
const salesCount = computed(() => Number(data.value?.kpis?.nombre_ventes) || 0)
const purchaseCost = computed(() => Math.max(0, totalRevenue.value - netMargin.value))
const marginRate = computed(() =>
  totalRevenue.value > 0 ? ((netMargin.value / totalRevenue.value) * 100).toFixed(1) : '0.0'
)
const costRatio = computed(() =>
  totalRevenue.value > 0 ? ((purchaseCost.value / totalRevenue.value) * 100).toFixed(1) : '0.0'
)
const avgBasket = computed(() =>
  salesCount.value > 0 ? totalRevenue.value / salesCount.value : 0
)
const hasMediaBuyerCommission = computed(() =>
  (Number(data.value?.commission_media_buyer?.commission_due) || 0) > 0
)

const vendorFilterOptions = computed(() => {
  const list = [{ id: '', label: "Toute l'équipe (Global)" }]
  vendorsList.value.forEach(u => {
    list.push({
      id: u.id,
      label: `${u.prenom} ${u.nom}`,
      subtitle: u.role?.label || 'Vendeur'
    })
  })
  return list
})

const clientFilterOptions = computed(() => {
  const list = [{ id: '', label: 'Tous les clients' }]
  clientsList.value.forEach(c => {
    list.push({
      id: c.id,
      label: c.nom,
      subtitle: c.numero || c.email || c.provenance?.label || ''
    })
  })
  return list
})

function toggleSellerSort(field) {
  if (sellerSortField.value === field) {
    sellerSortDir.value = sellerSortDir.value === 'asc' ? 'desc' : 'asc'
  } else {
    sellerSortField.value = field
    sellerSortDir.value = (field === 'ca' || field === 'sales' || field === 'points') ? 'desc' : 'asc'
  }
}

const filteredSellers = computed(() => {
  const raw = data.value?.classement_vendeurs || []
  if (!sellerSearch.value.trim()) {
    return raw.map((v, i) => ({ ...v, originalRank: i + 1 }))
  }
  const q = sellerSearch.value.trim().toLowerCase()
  return raw
    .map((v, i) => ({ ...v, originalRank: i + 1 }))
    .filter(v => {
      const name = (v.nom_complet || '').toLowerCase()
      const email = (v.email || '').toLowerCase()
      const role = (v.role || '').toLowerCase()
      return name.includes(q) || email.includes(q) || role.includes(q)
    })
})

const sortedFilteredSellers = computed(() => {
  const list = [...filteredSellers.value]
  const field = sellerSortField.value
  const factor = sellerSortDir.value === 'asc' ? 1 : -1

  return list.sort((a, b) => {
    switch (field) {
      case 'rank':
        return ((a.originalRank || 0) - (b.originalRank || 0)) * factor
      case 'name':
        return (a.nom_complet || '').localeCompare(b.nom_complet || '') * factor
      case 'ca':
        return ((Number(a.chiffre_affaires) || 0) - (Number(b.chiffre_affaires) || 0)) * factor
      case 'sales':
        return ((Number(a.nombre_ventes) || 0) - (Number(b.nombre_ventes) || 0)) * factor
      case 'points':
        return ((Number(a.points) || 0) - (Number(b.points) || 0)) * factor
      default:
        return 0
    }
  })
})

const sortedFilteredProducts = computed(() => {
  const raw = data.value?.top_produits || []
  let list = [...raw]
  if (productSearch.value.trim()) {
    const q = productSearch.value.trim().toLowerCase()
    list = list.filter(p => (p.produit__nom || '').toLowerCase().includes(q))
  }
  if (topProdSort.value === 'qty') {
    list.sort((a, b) => (Number(b.total_quantite) || 0) - (Number(a.total_quantite) || 0))
  } else {
    list.sort((a, b) => (Number(b.total_ca) || 0) - (Number(a.total_ca) || 0))
  }
  return list
})

const topProductMaxValue = computed(() => {
  const list = sortedFilteredProducts.value
  if (!list.length) return 1
  if (topProdSort.value === 'qty') {
    return Math.max(1, ...list.map(p => Number(p.total_quantite) || 0))
  }
  return Math.max(1, ...list.map(p => Number(p.total_ca) || 0))
})

function getProductBarWidth(prod) {
  const value = topProdSort.value === 'qty'
    ? (Number(prod.total_quantite) || 0)
    : (Number(prod.total_ca) || 0)
  return Math.max(4, Math.min(100, Math.round((value / topProductMaxValue.value) * 100)))
}

const hasActiveFilters = computed(() => {
  return !!(
    (!SOLO_MODE && filters.value.vendeur) ||
    filters.value.periode !== 'all' ||
    filters.value.methodes_paiement?.length ||
    (!SOLO_MODE && filters.value.client) ||
    filters.value.provenances?.length
  )
})

const activeVendorName = computed(() => {
  if (!filters.value.vendeur) return ''
  const v = vendorsList.value.find(u => String(u.id) === String(filters.value.vendeur))
  return v ? `${v.prenom} ${v.nom}` : ''
})

const activeClientName = computed(() => {
  if (!filters.value.client) return ''
  const c = clientsList.value.find(item => String(item.id) === String(filters.value.client))
  return c ? c.nom : ''
})

const provenanceOptions = computed(() => {
  return provenancesList.value.map(p => {
    const st = getProvenanceStyle(p.label)
    return {
      id: p.id,
      label: p.label,
      count: p.clients_count,
      color: {
        dot: st.dot,
        text: st.text,
        bg: st.bg
      }
    }
  })
})

const paymentMethodOptions = computed(() => {
  return paymentMethods.value.map(m => ({
    id: m.id,
    label: m.label,
    color: {
      dot: '#10B981',
      text: '#34D399'
    }
  }))
})

function toggleProvenanceFilter(id) {
  const idx = filters.value.provenances.indexOf(id)
  if (idx >= 0) {
    filters.value.provenances.splice(idx, 1)
  } else {
    filters.value.provenances.push(id)
  }
  loadDashboard()
}

function clearProvenancesFilter() {
  filters.value.provenances = []
  loadDashboard()
}

function removeProvenanceFilter(id) {
  const idx = filters.value.provenances.indexOf(id)
  if (idx >= 0) {
    filters.value.provenances.splice(idx, 1)
    loadDashboard()
  }
}

function removePaymentFilter(id) {
  const idx = filters.value.methodes_paiement.indexOf(id)
  if (idx >= 0) {
    filters.value.methodes_paiement.splice(idx, 1)
    loadDashboard()
  }
}

function getProvenanceLabel(id) {
  const p = provenancesList.value.find(item => String(item.id) === String(id))
  return p ? p.label : ''
}

function getPaymentMethodLabel(id) {
  const m = paymentMethods.value.find(item => String(item.id) === String(id))
  return m ? m.label : ''
}

function getProvenanceBadgeInlineStyle(label) {
  const st = getProvenanceStyle(label)
  return {
    backgroundColor: st.bg,
    color: st.text,
    border: `1px solid ${st.border}`
  }
}

function getProvenanceChipStyle(prov) {
  const isSelected = filters.value.provenances.includes(prov.id)
  const st = getProvenanceStyle(prov.label)
  if (isSelected) {
    return {
      backgroundColor: st.bg,
      borderColor: st.border,
      color: st.text
    }
  }
  return {}
}

const activePeriodLabel = computed(() => {
  switch (filters.value.periode) {
    case 'today': return "Aujourd'hui"
    case '7d': return '7 derniers jours'
    case 'month': return 'Ce mois-ci'
    case 'custom':
      if (filters.value.date_debut && filters.value.date_fin) {
        return `Du ${filters.value.date_debut} au ${filters.value.date_fin}`
      }
      return 'Dates personnalisées'
    default: return ''
  }
})

// Line / Area chart data (theme-reactive)
const salesChartData = computed(() => {
  const evols = data.value.evolution_ventes || []
  const light = isLight.value
  const lineColor = light ? '#0891B2' : '#0EA5E9'
  return {
    labels: evols.map(e => e.jour),
    datasets: [
      {
        label: 'Ventes',
        data: evols.map(e => e.nb_ventes),
        borderColor: lineColor,
        backgroundColor: light ? 'rgba(0, 210, 255, 0.14)' : 'rgba(14, 165, 233, 0.14)',
        borderWidth: 2,
        tension: 0.35,
        fill: true,
        pointBackgroundColor: lineColor,
        pointBorderColor: light ? '#FFFFFF' : '#0F172A',
        pointBorderWidth: 1.5,
        pointRadius: 3.5,
        pointHoverRadius: 5.5,
      }
    ]
  }
})

const lineChartOptions = computed(() => {
  const light = isLight.value
  const tickColor = light ? '#5B6B82' : '#7C8EA6'
  return {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: 'index',
      intersect: false,
    },
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: light ? '#FFFFFF' : '#151F33',
        borderColor: light ? 'rgba(15, 23, 42, 0.14)' : 'rgba(148, 163, 184, 0.2)',
        borderWidth: 1,
        titleColor: light ? '#0F172A' : '#F1F5F9',
        bodyColor: light ? '#0F172A' : '#F1F5F9',
        padding: 10,
        cornerRadius: 8,
        displayColors: false,
        callbacks: {
          label: (ctx) => `${formatNumber(ctx.parsed.y)} vente(s)`
        }
      }
    },
    scales: {
      x: {
        border: { display: false },
        grid: { display: false },
        ticks: { color: tickColor, font: { size: 11 }, maxRotation: 0, autoSkipPadding: 14 }
      },
      y: {
        beginAtZero: true,
        border: { display: false, dash: [4, 4] },
        grid: { color: light ? 'rgba(15, 23, 42, 0.07)' : 'rgba(148, 163, 184, 0.08)', tickLength: 0 },
        ticks: { color: tickColor, precision: 0, font: { size: 11 }, padding: 6 }
      }
    }
  }
})

// Payment breakdown + slim doughnut
const paymentTotalCount = computed(() => {
  const payments = data.value.repartition_paiements || []
  return payments.reduce((sum, p) => sum + (Number(p.nb_ventes) || 0), 0)
})

const paymentBreakdown = computed(() => {
  const payments = data.value.repartition_paiements || []
  const total = paymentTotalCount.value || 1
  return payments.map((p, idx) => {
    const count = Number(p.nb_ventes) || 0
    return {
      label: p.methode_paiement__label || 'Autre',
      count,
      pct: Math.round((count / total) * 100),
      color: PAYMENT_PALETTE[idx % PAYMENT_PALETTE.length]
    }
  })
})

const paymentChartData = computed(() => {
  const items = paymentBreakdown.value
  return {
    labels: items.map(i => i.label),
    datasets: [
      {
        data: items.map(i => i.count),
        backgroundColor: items.map(i => i.color),
        borderColor: isLight.value ? '#FFFFFF' : '#0F172A',
        borderWidth: 2,
        hoverOffset: 4,
      }
    ]
  }
})

const doughnutChartOptions = computed(() => {
  const light = isLight.value
  return {
    responsive: true,
    maintainAspectRatio: false,
    cutout: '72%',
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: light ? '#FFFFFF' : '#151F33',
        borderColor: light ? 'rgba(15, 23, 42, 0.14)' : 'rgba(148, 163, 184, 0.2)',
        borderWidth: 1,
        titleColor: light ? '#0F172A' : '#F1F5F9',
        bodyColor: light ? '#0F172A' : '#F1F5F9',
        padding: 10,
        cornerRadius: 8,
        callbacks: {
          label: (ctx) => {
            const val = Number(ctx.parsed) || 0
            const total = paymentTotalCount.value || 1
            const pct = Math.round((val / total) * 100)
            return `${formatNumber(val)} vente(s) (${pct}%)`
          }
        }
      }
    }
  }
})

const pad = (n) => String(n).padStart(2, '0')
const formatLocalDate = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

function setPeriodPreset(preset) {
  filters.value.periode = preset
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
  loadDashboard()
}

function toggleCustomDates() {
  if (filters.value.periode === 'custom') {
    setPeriodPreset('all')
  } else {
    filters.value.periode = 'custom'
  }
}

function onCustomDateChange() {
  if (filters.value.date_debut && filters.value.date_fin && filters.value.date_debut > filters.value.date_fin) {
    const temp = filters.value.date_debut
    filters.value.date_debut = filters.value.date_fin
    filters.value.date_fin = temp
  }
  loadDashboard()
}

function toggleMyDashboard() {
  if (!user.value?.id) return
  if (String(filters.value.vendeur) === String(user.value.id)) {
    filters.value.vendeur = ''
  } else {
    filters.value.vendeur = user.value.id
  }
  loadDashboard()
}

function resetFilters() {
  filters.value = {
    vendeur: '',
    periode: 'all',
    date_debut: '',
    date_fin: '',
    methodes_paiement: [],
    client: '',
    provenances: [],
  }
  loadDashboard()
}

async function fetchDependencies() {
  try {
    const requests = [
      apiClient.get('/ventes/methodes-paiement/').catch(() => ({ data: [] })),
      apiClient.get('/clients/provenances/').catch(() => ({ data: [] })),
    ]
    if (!SOLO_MODE) {
      requests.push(
        apiClient.get('/auth/users/').catch(() => ({ data: [] })),
        apiClient.get('/clients/').catch(() => ({ data: [] }))
      )
    }
    const results = await Promise.all(requests)
    paymentMethods.value = results[0].data.results || results[0].data || []
    provenancesList.value = results[1].data.results || results[1].data || []
    if (!SOLO_MODE) {
      vendorsList.value = results[2].data.results || results[2].data || []
      clientsList.value = results[3].data.results || results[3].data || []
    }
  } catch (err) {
    console.error('Erreur chargement dépendances dashboard:', err)
  }
}

async function fetchRecentSales() {
  if (!SOLO_MODE) return
  loadingRecent.value = true
  try {
    const res = await apiClient.get('/ventes/?ordering=-date')
    const raw = res.data?.results ?? res.data
    recentSales.value = Array.isArray(raw) ? raw.slice(0, 7) : []
  } catch (err) {
    console.error('Erreur chargement dernières ventes:', err)
    recentSales.value = []
  } finally {
    loadingRecent.value = false
    hasLoadedRecentOnce.value = true
  }
}

async function loadDashboard() {
  loading.value = true
  try {
    const params = {}
    if (!SOLO_MODE && filters.value.vendeur) params.vendeur = filters.value.vendeur
    if (filters.value.date_debut) params.date_debut = filters.value.date_debut
    if (filters.value.date_fin) params.date_fin = filters.value.date_fin
    if (!SOLO_MODE && filters.value.client) params.client = filters.value.client

    if (filters.value.provenances?.length) {
      params.provenances = filters.value.provenances.join(',')
    }
    if (filters.value.methodes_paiement?.length) {
      params.methodes_paiement = filters.value.methodes_paiement.join(',')
    }

    const tasks = [apiClient.get('/ventes/dashboard/', { params })]
    if (SOLO_MODE) {
      tasks.push(fetchRecentSales())
    }
    const [res] = await Promise.all(tasks)
    data.value = res.data
  } catch (err) {
    console.error('Erreur chargement dashboard:', err)
    toast.error('Impossible de charger les données du tableau de bord.')
  } finally {
    loading.value = false
    hasLoadedOnce.value = true
  }
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  try {
    const d = new Date(dateStr)
    return d.toLocaleDateString('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' })
  } catch {
    return dateStr
  }
}

function formatShortDate(dateStr) {
  if (!dateStr) return '—'
  try {
    const d = new Date(dateStr)
    if (isNaN(d.getTime())) return String(dateStr).slice(0, 10)
    return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}`
  } catch {
    return String(dateStr).slice(0, 10)
  }
}

// Community Manager Commission Modal & Settings (Multi-règles & Historique)
const showCmConfigModal = ref(false)
const savingCmConfig = ref(false)
const loadingCmRules = ref(false)
const deletingCmRuleId = ref(null)
const cmConfigError = ref('')
const cmConfigSuccess = ref('')
const cmRulesList = ref([])
const editingCmRuleId = ref(null)
const cmConfigForm = ref({
  nom: '',
  taux_commission: 20,
  date_debut: new Date().toISOString().split('T')[0],
  date_fin: '',
  provenances: [],
  is_active: true,
  notes: ''
})

function formatCmPeriod(dateDebut, dateFin) {
  if (!dateDebut) return 'Date non définie'
  if (dateFin) {
    return `Du ${formatDate(dateDebut)} au ${formatDate(dateFin)}`
  }
  return `Depuis le ${formatDate(dateDebut)} (en cours)`
}

function getCmRuleStatus(rule) {
  if (!rule.is_active) {
    return { label: 'Désactivée', badgeClass: 'badge-neutral' }
  }
  const today = new Date().toISOString().split('T')[0]
  if (rule.date_fin && rule.date_fin < today) {
    return { label: 'Clôturée', badgeClass: 'badge-warning' }
  }
  if (rule.date_debut && rule.date_debut > today) {
    return { label: 'Planifiée', badgeClass: 'badge-primary' }
  }
  return { label: 'En cours', badgeClass: 'badge-success' }
}

function getRuleProvenancesLabel(rule) {
  const list = rule.provenances_details || rule.provenances || []
  if (!list.length) return 'Tous les canaux'
  if (typeof list[0] === 'object' && list[0] !== null) {
    return list.map(p => p.label).join(', ')
  }
  const map = new Map(provenancesList.value.map(p => [p.id, p.label]))
  return list.map(id => map.get(id) || `#${id}`).join(', ')
}

function extractRuleProvenanceIds(rule) {
  const list = rule.provenances || []
  return list.map(p => (typeof p === 'object' && p !== null ? p.id : p))
}

function editCmRule(rule) {
  editingCmRuleId.value = rule.id
  cmConfigForm.value = {
    nom: rule.nom || '',
    taux_commission: Number(rule.taux_commission ?? 20),
    date_debut: rule.date_debut ? String(rule.date_debut).split('T')[0] : new Date().toISOString().split('T')[0],
    date_fin: rule.date_fin ? String(rule.date_fin).split('T')[0] : '',
    provenances: extractRuleProvenanceIds(rule),
    is_active: rule.is_active ?? true,
    notes: rule.notes || ''
  }
  cmConfigError.value = ''
  cmConfigSuccess.value = ''
}

function startNewCmRule() {
  editingCmRuleId.value = null
  let suggestedStart = new Date().toISOString().split('T')[0]
  const latestWithEnd = cmRulesList.value.find(r => r.is_active && r.date_fin)
  if (latestWithEnd?.date_fin) {
    const d = new Date(`${latestWithEnd.date_fin}T00:00:00`)
    if (!isNaN(d.getTime())) {
      d.setDate(d.getDate() + 1)
      suggestedStart = d.toISOString().split('T')[0]
    }
  }
  const nextIndex = cmRulesList.value.length + 1
  cmConfigForm.value = {
    nom: `CM ${nextIndex}`,
    taux_commission: 20,
    date_debut: suggestedStart,
    date_fin: '',
    provenances: provenancesList.value
      .filter(p => /facebook|whatsapp|reseaux|instagram|tiktok/i.test(p.label))
      .map(p => p.id),
    is_active: true,
    notes: ''
  }
  cmConfigError.value = ''
  cmConfigSuccess.value = ''
}

async function fetchCmRules() {
  loadingCmRules.value = true
  try {
    const res = await apiClient.get('/ventes/commission-cm/rules/')
    cmRulesList.value = Array.isArray(res.data) ? res.data : []
  } catch (err) {
    console.error('Erreur chargement règles CM:', err)
    cmRulesList.value = data.value?.commission_cm?.rules || []
  } finally {
    loadingCmRules.value = false
  }
}

async function openCmConfigModal() {
  if (!isSuperAdmin.value) return
  cmConfigError.value = ''
  cmConfigSuccess.value = ''
  showCmConfigModal.value = true
  await fetchCmRules()
  if (cmRulesList.value.length > 0) {
    const primaryId = data.value?.commission_cm?.config?.id
    const target = cmRulesList.value.find(r => r.id === primaryId) || cmRulesList.value[0]
    editCmRule(target)
  } else {
    startNewCmRule()
  }
}

function formatApiError(err) {
  const d = err?.response?.data
  if (!d) return err?.message || 'Erreur lors de la sauvegarde.'
  if (typeof d === 'string') return d
  if (d.error) return d.error
  if (d.detail) return d.detail
  const msgs = []
  for (const [, val] of Object.entries(d)) {
    if (Array.isArray(val)) msgs.push(...val)
    else if (typeof val === 'string') msgs.push(val)
  }
  return msgs.join(' ') || 'Erreur lors de la sauvegarde.'
}

async function saveCmConfig() {
  if (!isSuperAdmin.value) return
  savingCmConfig.value = true
  cmConfigError.value = ''
  cmConfigSuccess.value = ''
  try {
    const payload = {
      nom: cmConfigForm.value.nom?.trim() || '',
      taux_commission: cmConfigForm.value.taux_commission,
      date_debut: cmConfigForm.value.date_debut,
      date_fin: cmConfigForm.value.date_fin || null,
      provenances: cmConfigForm.value.provenances || [],
      is_active: Boolean(cmConfigForm.value.is_active),
      notes: cmConfigForm.value.notes || ''
    }

    let savedRule
    if (editingCmRuleId.value) {
      const res = await apiClient.put(`/ventes/commission-cm/rules/${editingCmRuleId.value}/`, payload)
      savedRule = res.data
      cmConfigSuccess.value = 'Règle CM mise à jour avec succès.'
      toast.success('Règle CM mise à jour avec succès.')
    } else {
      const res = await apiClient.post('/ventes/commission-cm/rules/', payload)
      savedRule = res.data
      editingCmRuleId.value = savedRule.id
      cmConfigSuccess.value = "Nouvelle règle CM ajoutée et conservée dans l'historique."
      toast.success('Nouvelle règle CM ajoutée.')
    }

    await fetchCmRules()
    if (savedRule?.id) {
      const refreshed = cmRulesList.value.find(r => r.id === savedRule.id)
      if (refreshed) {
        editingCmRuleId.value = refreshed.id
      }
    }
    await loadDashboard()
  } catch (err) {
    console.error('Erreur sauvegarde config commission CM:', err)
    cmConfigError.value = formatApiError(err)
    toast.error(cmConfigError.value)
  } finally {
    savingCmConfig.value = false
  }
}

async function deleteCmRule(rule) {
  if (!isSuperAdmin.value) return
  const label = rule.nom || `Règle CM #${rule.id}`
  if (!window.confirm(`Supprimer définitivement la règle « ${label} » ?`)) return
  deletingCmRuleId.value = rule.id
  cmConfigError.value = ''
  cmConfigSuccess.value = ''
  try {
    await apiClient.delete(`/ventes/commission-cm/rules/${rule.id}/`)
    await fetchCmRules()
    if (editingCmRuleId.value === rule.id) {
      if (cmRulesList.value.length > 0) editCmRule(cmRulesList.value[0])
      else startNewCmRule()
    }
    cmConfigSuccess.value = `Règle « ${label} » supprimée.`
    toast.success(`Règle « ${label} » supprimée.`)
    await loadDashboard()
  } catch (err) {
    console.error('Erreur suppression règle CM:', err)
    cmConfigError.value = formatApiError(err)
    toast.error(cmConfigError.value)
  } finally {
    deletingCmRuleId.value = null
  }
}

// Media Buyer Commission Modal & Settings
const showConfigModal = ref(false)
const savingConfig = ref(false)
const configError = ref('')
const configForm = ref({
  cout_pub: 0,
  regle_ca: 10,
  regle_benefice: 30,
  seuil_marge: 40,
  base_recouvrement: 'benefice',
  provenances: []
})

function openCommissionConfigModal() {
  if (!isSuperAdmin.value) return
  const current = data.value?.commission_media_buyer?.config
  if (current) {
    configForm.value = {
      cout_pub: current.cout_pub ?? 0,
      regle_ca: current.regle_ca ?? 10,
      regle_benefice: current.regle_benefice ?? 30,
      seuil_marge: current.seuil_marge ?? 40,
      base_recouvrement: current.base_recouvrement ?? 'benefice',
      provenances: (current.provenances || []).map(p => p.id)
    }
  } else {
    configForm.value = {
      cout_pub: 0,
      regle_ca: 10,
      regle_benefice: 30,
      seuil_marge: 40,
      base_recouvrement: 'benefice',
      provenances: provenancesList.value
        .filter(p => /facebook|whatsapp/i.test(p.label))
        .map(p => p.id)
    }
  }
  configError.value = ''
  showConfigModal.value = true
}

async function saveCommissionConfig() {
  if (!isSuperAdmin.value) return
  savingConfig.value = true
  configError.value = ''
  try {
    await apiClient.put('/ventes/commission-media-buyer/', configForm.value)
    showConfigModal.value = false
    toast.success('Paramètres Media Buyer enregistrés.')
    await loadDashboard()
  } catch (err) {
    console.error('Erreur sauvegarde config commission:', err)
    configError.value = err.response?.data?.error || err.message || 'Erreur lors de la sauvegarde.'
    toast.error(configError.value)
  } finally {
    savingConfig.value = false
  }
}

// Synchronisation Google Sheet
const isSyncingSheet = ref(false)
async function syncGoogleSheet() {
  if (!isSuperAdmin.value) return
  isSyncingSheet.value = true
  try {
    const res = await apiClient.post('/ventes/google-sheet-sync/')
    if (res.data?.status === 'success') {
      if (Array.isArray(res.data?.financials)) {
        const lastMonth = res.data.financials[res.data.financials.length - 1]
        const net = formatAriary(lastMonth?.revenu_net || 0)
        const count = res.data.synced_count || res.data.financials.length
        toast.success(`Google Sheet synchronisé : ${formatNumber(count)} mois (mois courant : ${net}).`)
      } else {
        const net = formatAriary(res.data?.financials?.revenu_net || 0)
        const month = res.data?.sheet_response?.sheet || `${res.data?.financials?.month}/${res.data?.financials?.year}` || 'le mois'
        toast.success(`Google Sheet synchronisé : ${net} envoyé pour ${month}.`)
      }
    } else if (res.data?.status === 'skipped') {
      toast.warning(`${res.data?.message || 'Synchronisation ignorée.'} Configurez GOOGLE_SHEET_WEBHOOK_URL dans backend/.env.`)
    } else {
      toast.error(res.data?.message || 'Échec de la synchronisation Google Sheet.')
    }
  } catch (err) {
    const msg = err.response?.data?.message || err.message || 'Erreur lors de la synchronisation Google Sheet.'
    toast.error(msg)
  } finally {
    isSyncingSheet.value = false
  }
}

function onSyncEvent() {
  loadDashboard()
}

onMounted(async () => {
  window.addEventListener('database-synced', onSyncEvent)
  await fetchDependencies()
  await loadDashboard()
})

onUnmounted(() => {
  window.removeEventListener('database-synced', onSyncEvent)
})
</script>

<style scoped>
.dashboard-view {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.dashboard-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

/* ================================================================
   ROW 1 — SOLO COMPACT TOOLBAR (~44px)
   ================================================================ */
.solo-toolbar {
  padding: 0.45rem 0.65rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.solo-toolbar-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  min-height: 34px;
  flex-wrap: wrap;
}

.solo-toolbar-left {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
  flex: 1;
  min-width: 0;
}

.solo-toolbar-right {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-shrink: 0;
}

.solo-toolbar :deep(.multi-select-dropdown) {
  min-width: 158px;
}

.solo-toolbar :deep(.ms-trigger-btn) {
  height: 32px;
  padding: 0 0.65rem;
  font-size: 0.78rem;
  border-radius: var(--radius-sm);
}

.solo-inline-dates {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 0 0.5rem;
  height: 32px;
}

.solo-date-lbl {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
}

.solo-date-input {
  min-height: 24px;
  height: 24px;
  padding: 0 0.35rem;
  font-size: 0.75rem;
  border: none;
  background: transparent;
  width: 118px;
}

.solo-date-input:focus {
  box-shadow: none;
}

.solo-reset-btn {
  height: 32px;
  padding: 0 0.6rem;
  font-size: 0.76rem;
}

.solo-refresh-btn {
  width: 32px;
  height: 32px;
}

.dash-period-presets {
  display: inline-flex;
  align-items: center;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 2px;
  gap: 2px;
  height: 32px;
}

.dash-preset-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  background: transparent;
  border: none;
  color: var(--text-secondary);
  padding: 0 0.6rem;
  height: 26px;
  font-family: var(--font-sans);
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: var(--radius-xs);
  cursor: pointer;
  white-space: nowrap;
  transition: background-color var(--transition-fast), color var(--transition-fast);
}

.dash-preset-btn:hover:not(.active) {
  color: var(--text-main);
  background: rgba(148, 163, 184, 0.08);
}

.dash-preset-btn.active {
  background: var(--primary);
  color: var(--text-inverse);
  font-weight: 700;
}

.dash-preset-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* TEAM MODE FILTER BAR */
.dashboard-filter-bar {
  padding: 1rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.dash-filters-row {
  display: flex;
  align-items: flex-end;
  gap: 1rem;
  flex-wrap: wrap;
}

.filter-group-dash {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.filter-vendor-dash {
  flex: 1;
  min-width: 260px;
}

.vendor-input-group {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.filter-vendor-dash :deep(.searchable-select) {
  flex: 1;
  min-width: 180px;
}

.filter-client-dash :deep(.searchable-select) {
  min-width: 170px;
}

.btn-my-shortcut {
  white-space: nowrap;
  flex-shrink: 0;
  height: 32px;
}

.filter-label-dash {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 0.35rem;
  letter-spacing: 0.04em;
}

.dash-date-inputs {
  display: flex;
  align-items: center;
  gap: 0.35rem;
}

.date-input-dash {
  width: 130px;
  font-size: 0.78rem;
  min-height: 32px;
  padding: 0.3rem 0.5rem;
}

.sep {
  color: var(--text-muted);
}

.reset-group {
  margin-left: auto;
}

.dash-provenance-chips-bar {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem 0.75rem;
  background: var(--bg-inset);
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  overflow-x: auto;
}

.quick-bar-label {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
  white-space: nowrap;
}

.quick-chips-scroll {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  overflow-x: auto;
}

.prov-chip-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.25rem 0.65rem;
  border-radius: var(--radius-full);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
  font-size: 0.74rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast);
}

.prov-chip-btn:hover {
  background: var(--bg-surface-3);
  color: var(--text-main);
  border-color: var(--border-default);
}

.prov-chip-btn.active-all {
  background: var(--primary-soft);
  border-color: var(--primary-border);
  color: var(--primary-hover);
}

.prov-chip-btn.active {
  font-weight: 700;
}

.chip-dot {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-full);
  flex-shrink: 0;
}

.chip-check {
  margin-left: -0.1rem;
}

.dash-active-filters-bar {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  padding-top: 0.5rem;
  border-top: 1px solid var(--border-subtle);
  flex-wrap: wrap;
}

.filter-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
  padding: 0.15rem 0.55rem;
  border-radius: var(--radius-full);
  font-size: 0.72rem;
  font-weight: 600;
}

.pill-dot {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-full);
}

.pill-remove-btn {
  background: none;
  border: none;
  color: inherit;
  opacity: 0.7;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 1px;
  border-radius: var(--radius-full);
  transition: opacity var(--transition-fast), background-color var(--transition-fast), color var(--transition-fast);
}

.pill-remove-btn:hover {
  opacity: 1;
  color: var(--rose-text);
  background: var(--rose-soft);
}

/* ================================================================
   ROW 2 — 4-COLUMN SOLO KPI STRIP
   ================================================================ */
.solo-kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 0.9rem;
}

@media (max-width: 1120px) {
  .solo-kpi-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 600px) {
  .solo-kpi-grid {
    grid-template-columns: 1fr;
  }
}

.solo-kpi-card {
  padding: 1rem 1.15rem;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  min-width: 0;
}

.solo-kpi-margin {
  border-top: 2px solid var(--emerald);
}

.solo-kpi-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.solo-kpi-label {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.solo-kpi-icon {
  width: 30px;
  height: 30px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.solo-kpi-value {
  font-family: var(--font-sans);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  font-size: 1.45rem;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.2;
  color: var(--text-main);
}

.solo-kpi-sub {
  font-size: 0.74rem;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.text-main {
  color: var(--text-main);
}

.kpi-skel-val {
  height: 28px;
  width: 72%;
  margin: 2px 0;
}

.kpi-skel-short {
  width: 38%;
}

.kpi-skel-sub {
  height: 13px;
  width: 55%;
}

.icon-primary {
  background: var(--primary-soft);
  color: var(--primary);
}

.icon-emerald {
  background: var(--emerald-soft);
  color: var(--emerald-text);
}

.icon-amber {
  background: var(--amber-soft);
  color: var(--amber-text);
}

.icon-slate {
  background: var(--bg-surface-2);
  color: var(--text-secondary);
  border: 1px solid var(--border-subtle);
}

/* ================================================================
   ROW 3 — CHARTS (1.75fr 1fr, 290px height, stack < 1024px)
   ================================================================ */
.charts-grid {
  display: grid;
  grid-template-columns: 1.75fr 1fr;
  gap: 0.9rem;
}

@media (max-width: 1024px) {
  .charts-grid {
    grid-template-columns: 1fr;
  }
}

.chart-card {
  height: 290px;
  padding: 1rem 1.15rem;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.chart-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
  flex-shrink: 0;
}

.chart-header h3 {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.25;
}

.chart-container {
  flex: 1;
  min-height: 0;
  position: relative;
}

.chart-skeleton {
  flex: 1;
  display: flex;
  min-height: 0;
}

.chart-skel-area {
  width: 100%;
  height: 100%;
  border-radius: var(--radius-sm);
}

.chart-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
  font-size: 0.82rem;
}

/* Doughnut + Custom HTML Side Legend */
.doughnut-layout {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  gap: 1.1rem;
}

.doughnut-canvas-wrap {
  position: relative;
  flex: 0 0 156px;
  width: 156px;
  height: 156px;
}

.doughnut-center {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  pointer-events: none;
}

.doughnut-center-val {
  font-size: 1.3rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.1;
}

.doughnut-center-lbl {
  font-size: 0.68rem;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-top: 2px;
}

.payment-legend-list {
  list-style: none;
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  max-height: 196px;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.payment-legend-item {
  display: grid;
  grid-template-columns: 8px minmax(0, 1fr) auto 38px;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8rem;
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: var(--radius-full);
  flex-shrink: 0;
}

.legend-name {
  color: var(--text-main);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.legend-count {
  color: var(--text-secondary);
  font-size: 0.76rem;
  font-family: var(--font-mono);
}

.legend-pct {
  color: var(--text-muted);
  font-size: 0.74rem;
  text-align: right;
  font-weight: 600;
}

@media (max-width: 480px) {
  .chart-card {
    height: auto;
    min-height: 280px;
  }
  .doughnut-layout {
    flex-direction: column;
    gap: 0.75rem;
  }
  .payment-legend-list {
    width: 100%;
  }
}

/* ================================================================
   ROW 4 — BOTTOM 2-COLUMN OPERATIONAL GRID (1fr 1fr)
   ================================================================ */
.bottom-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.9rem;
}

@media (max-width: 1024px) {
  .bottom-grid {
    grid-template-columns: 1fr;
  }
}

.op-card {
  padding: 1rem 1.15rem;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  min-width: 0;
}

.op-card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.65rem;
  flex-wrap: wrap;
  padding-bottom: 0.7rem;
  border-bottom: 1px solid var(--border-subtle);
}

.title-with-icon {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.title-with-icon h3 {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--text-main);
}

.table-tools-row {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-wrap: nowrap;
}

.table-search-box {
  position: relative;
  display: flex;
  align-items: center;
}

.table-search-box .search-ic {
  position: absolute;
  left: 0.55rem;
  pointer-events: none;
}

.table-search-input {
  background: var(--bg-input);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  height: 28px;
  padding: 0 1.45rem 0 1.65rem;
  font-family: var(--font-sans);
  font-size: 0.76rem;
  color: var(--text-main);
  outline: none;
  width: 132px;
  transition: border-color var(--transition-fast), box-shadow var(--transition-fast);
}

.table-search-input::placeholder {
  color: var(--text-muted);
}

.table-search-input:focus {
  border-color: var(--primary);
  box-shadow: var(--focus-ring);
}

.btn-clear-search-sm {
  position: absolute;
  right: 0.35rem;
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px;
}

.btn-clear-search-sm:hover {
  color: var(--text-main);
}

.top-prod-sort-btns {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  background: var(--bg-inset);
  padding: 2px;
  height: 28px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
  flex-shrink: 0;
}

.btn-sort-pill {
  background: transparent;
  border: none;
  color: var(--text-secondary);
  font-family: var(--font-sans);
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0 0.55rem;
  height: 22px;
  border-radius: var(--radius-xs);
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
  transition: background-color var(--transition-fast), color var(--transition-fast);
}

.btn-sort-pill:hover:not(.active) {
  color: var(--text-main);
}

.btn-sort-pill.active {
  background: var(--primary-soft);
  color: var(--primary-hover);
}

/* Top Products with 4px progress bars */
.top-products-list {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.product-item {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 0.55rem 0.65rem;
  border-radius: var(--radius-sm);
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
}

.prod-rank {
  width: 22px;
  height: 22px;
  border-radius: var(--radius-xs);
  background: var(--bg-surface-2);
  color: var(--text-secondary);
  font-size: 0.72rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;
}

.prod-rank-top {
  background: var(--primary-soft);
  color: var(--primary-hover);
  border: 1px solid var(--primary-border);
}

.prod-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.prod-line-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.prod-name {
  font-size: 0.83rem;
  font-weight: 600;
  color: var(--text-main);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.prod-metric {
  font-size: 0.8rem;
  font-weight: 600;
  flex-shrink: 0;
}

.prod-progress-track {
  width: 100%;
  height: 4px;
  background: var(--bg-surface-3);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.prod-progress-fill {
  height: 100%;
  background: var(--primary);
  border-radius: var(--radius-full);
  transition: width 0.35s ease;
}

.prod-line-meta {
  font-size: 0.72rem;
  color: var(--text-muted);
}

/* Dernières Ventes (Solo Mode) */
.see-all-link {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--primary-hover);
  text-decoration: none;
  white-space: nowrap;
  transition: opacity var(--transition-fast);
}

.see-all-link:hover {
  opacity: 0.8;
  text-decoration: underline;
}

.recent-sales-list {
  display: flex;
  flex-direction: column;
}

.recent-sale-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.68rem 0.4rem;
  border-bottom: 1px solid var(--border-subtle);
  transition: background-color var(--transition-fast);
}

.recent-sale-row:last-child {
  border-bottom: none;
}

.recent-sale-row:hover {
  background: rgba(148, 163, 184, 0.04);
}

.rs-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-width: 0;
  flex: 1;
}

.rs-date {
  font-size: 0.75rem;
  font-family: var(--font-mono);
  color: var(--text-muted);
  flex-shrink: 0;
  width: 44px;
}

.rs-client {
  font-size: 0.84rem;
  font-weight: 600;
  color: var(--text-main);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rs-right {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-shrink: 0;
}

.rs-pay-pill {
  font-size: 0.68rem;
  padding: 0.15rem 0.5rem;
}

.rs-amount {
  font-size: 0.84rem;
  font-weight: 700;
  color: var(--emerald-text);
  min-width: 96px;
  text-align: right;
}

.list-skeleton {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.list-skel-row {
  height: 36px;
  width: 100%;
  border-radius: var(--radius-sm);
}

.empty-inline {
  padding: 1.5rem 0.5rem;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.82rem;
}

/* ================================================================
   TEAM / NON-SOLO STYLES (Obsidian Telemetry tokens, zero neon)
   ================================================================ */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
  gap: 0.9rem;
}

.kpi-card {
  padding: 1rem 1.15rem;
  display: flex;
  flex-direction: column;
}

.kpi-card-net-admin {
  border-top: 2px solid var(--emerald);
}

.kpi-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.6rem;
}

.kpi-title {
  color: var(--text-secondary);
  font-size: 0.8rem;
  font-weight: 600;
}

.kpi-icon-box {
  width: 34px;
  height: 34px;
  border-radius: var(--radius-sm);
  display: flex;
  align-items: center;
  justify-content: center;
}

.kpi-value {
  font-size: 1.5rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  margin-bottom: 0.45rem;
}

.kpi-subtext {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.78rem;
  flex-wrap: wrap;
}

.btn-config-shortcut {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.15rem 0.5rem;
  border-radius: var(--radius-xs);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-default);
  color: var(--text-main);
  cursor: pointer;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.btn-config-shortcut:hover {
  background: var(--bg-surface-3);
  border-color: var(--border-strong);
}

/* Admin Finance Section */
.admin-finance-section,
.cm-sales-section,
.media-buyer-section {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  padding: 1.25rem;
}

.af-header,
.cm-section-header,
.mb-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.85rem;
  padding-bottom: 0.85rem;
  border-bottom: 1px solid var(--border-subtle);
}

.af-header-title-wrap,
.cm-header-title-wrap,
.mb-header-title-wrap {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
}

.af-header-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.af-icon-badge,
.cm-icon-badge,
.mb-icon-badge {
  width: 36px;
  height: 36px;
  border-radius: var(--radius-sm);
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.af-title-row,
.cm-title-row,
.mb-title-row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.af-title,
.cm-title,
.mb-title {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}

.af-waterfall-grid {
  display: flex;
  align-items: stretch;
  justify-content: space-between;
  gap: 0.65rem;
  flex-wrap: wrap;
}

.af-card {
  flex: 1;
  min-width: 180px;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 0.9rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.af-card.step-marge {
  border-color: var(--emerald-border);
}

.af-card.step-mb {
  border-color: var(--amber-border);
}

.af-card.step-net {
  border: 1px solid var(--emerald-border);
  border-top: 2px solid var(--emerald);
  background: var(--emerald-soft);
}

.af-step-label {
  font-size: 0.66rem;
  font-weight: 700;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.af-step-val {
  font-size: 1.15rem;
  font-weight: 700;
  line-height: 1.25;
}

.af-step-sub {
  font-size: 0.72rem;
}

.af-operator {
  align-self: center;
  width: 28px;
  height: 28px;
  border-radius: var(--radius-full);
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

@media (max-width: 900px) {
  .af-waterfall-grid {
    flex-direction: column;
  }
  .af-operator {
    margin: -0.15rem 0;
  }
}

/* CM Banner & Applied Rules */
.cm-banner-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  border-top: 2px solid var(--primary);
}

.cm-banner-left {
  display: flex;
  align-items: center;
  gap: 0.9rem;
}

.cm-badge-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.cm-role-pill {
  display: inline-block;
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--primary-hover);
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  padding: 0.15rem 0.55rem;
  border-radius: var(--radius-full);
  margin-bottom: 0.25rem;
}

.cm-banner-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 0.2rem 0;
}

.cm-banner-desc {
  font-size: 0.82rem;
  color: var(--text-secondary);
  margin: 0;
  max-width: 560px;
}

.cm-hero-stat {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  background: var(--bg-inset);
  padding: 0.75rem 1.1rem;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
}

.cm-hero-label {
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--text-secondary);
}

.cm-hero-val {
  font-size: 1.4rem;
  font-weight: 700;
}

.cm-hero-sub {
  font-size: 0.72rem;
  color: var(--text-muted);
}

.cm-applied-rules-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 0.65rem;
}

.cm-applied-rule-chip {
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 0.7rem 0.9rem;
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
}

.cm-ar-top,
.cm-ar-stats {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.cm-ar-name {
  font-weight: 700;
  font-size: 0.82rem;
  color: var(--text-main);
}

/* Media Buyer Details */
.provenance-tags {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.prov-tag-label {
  font-size: 0.72rem;
  color: var(--text-secondary);
  font-weight: 600;
}

.mb-content-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 1rem;
}

.mb-box {
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.mb-box-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.mb-box-title {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.mb-progress-block {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.mb-progress-info,
.mb-progress-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.78rem;
  color: var(--text-secondary);
}

.progress-bar-track {
  width: 100%;
  height: 8px;
  background: var(--bg-surface-3);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.progress-bar-fill {
  height: 100%;
  background: var(--primary);
  border-radius: var(--radius-full);
  transition: width 0.5s ease;
}

.progress-bar-fill.fill-complete {
  background: var(--emerald);
}

.mb-notice {
  display: flex;
  align-items: flex-start;
  gap: 0.55rem;
  font-size: 0.79rem;
  line-height: 1.45;
  padding: 0.7rem 0.85rem;
  border-radius: var(--radius-sm);
}

.notice-success {
  background: var(--emerald-soft);
  border: 1px solid var(--emerald-border);
  color: var(--emerald-text);
}

.notice-warning {
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
  color: var(--amber-text);
}

.rules-cards-stack {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.rule-detail-card {
  padding: 0.75rem 0.9rem;
  border-radius: var(--radius-sm);
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.rule-card-top,
.rule-card-body {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.rule-pct {
  font-size: 0.74rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.rule-stat {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.8rem;
}

.rule-stat .lbl {
  color: var(--text-muted);
  font-size: 0.75rem;
}

.rule-total-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.75rem 0.9rem;
  border-radius: var(--radius-sm);
  background: var(--amber-soft);
  border: 1px solid var(--amber-border);
}

.total-lbl {
  font-size: 0.8rem;
  font-weight: 700;
  color: var(--text-main);
}

.total-val {
  font-size: 1.05rem;
  font-weight: 700;
}

.text-muted-strikethrough {
  color: var(--text-muted);
  text-decoration: line-through;
}

/* Seller Leaderboard */
.cursor-pointer {
  cursor: pointer;
  user-select: none;
}

.th-sort-wrap {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
}

.sort-icon {
  color: var(--text-muted);
  opacity: 0.65;
}

th:hover .sort-icon {
  opacity: 1;
  color: var(--primary);
}

.rank-pill {
  display: inline-flex;
  padding: 0.15rem 0.45rem;
  border-radius: var(--radius-xs);
  font-size: 0.72rem;
  font-weight: 700;
  background: var(--bg-surface-2);
  color: var(--text-secondary);
}

.rank-1 { background: var(--amber-soft); color: var(--amber-text); border: 1px solid var(--amber-border); }
.rank-2 { background: var(--bg-surface-3); color: var(--text-main); border: 1px solid var(--border-default); }
.rank-3 { background: var(--primary-soft); color: var(--primary-hover); border: 1px solid var(--primary-border); }

/* Modals (inside BaseModal) */
.modal-form-stack,
.cm-modal-stack {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.mb-0 {
  margin-bottom: 0;
}

.form-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.85rem;
}

@media (max-width: 600px) {
  .form-row-2 {
    grid-template-columns: 1fr;
  }
}

.provenances-checkbox-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.65rem;
  background: var(--bg-inset);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
}

.prov-checkbox-label {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.8rem;
  color: var(--text-main);
  cursor: pointer;
  padding: 0.25rem 0.55rem;
  border-radius: var(--radius-xs);
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
}

.cm-rules-history-section {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.cm-rules-history-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.cm-rules-list {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  max-height: 200px;
  overflow-y: auto;
  padding-right: 0.2rem;
}

.cm-rule-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.6rem 0.8rem;
  border-radius: var(--radius-sm);
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  transition: border-color var(--transition-fast), background-color var(--transition-fast);
}

.cm-rule-item:hover {
  border-color: var(--border-default);
  background: var(--bg-surface-1);
}

.cm-rule-item.is-selected {
  border-color: var(--primary);
  background: var(--primary-soft);
}

.cm-rule-item.is-inactive {
  opacity: 0.65;
}

.cm-rule-item-main {
  flex: 1;
  min-width: 0;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.cm-rule-item-top {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-wrap: wrap;
}

.cm-rule-name {
  font-weight: 700;
  font-size: 0.83rem;
  color: var(--text-main);
}

.cm-rule-item-meta {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.cm-rule-item-actions {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  flex-shrink: 0;
}

.btn-icon-danger:hover:not(:disabled) {
  background: var(--rose-soft);
  border-color: var(--rose-border);
  color: var(--rose-text);
}

.cm-modal-divider {
  border: none;
  border-top: 1px solid var(--border-subtle);
  margin: 0;
}

.cm-form-mode-banner {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  padding: 0.6rem 0.8rem;
  border-radius: var(--radius-sm);
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
}

.btn-link-xs {
  background: none;
  border: none;
  color: var(--primary-hover);
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
  padding: 0;
  text-decoration: underline;
}

.cm-active-toggle-group {
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.cm-active-checkbox {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8rem;
  color: var(--text-main);
  cursor: pointer;
  min-height: 36px;
}

.alert-danger-box {
  background: var(--rose-soft);
  border: 1px solid var(--rose-border);
  color: var(--rose-text);
  padding: 0.6rem 0.85rem;
  border-radius: var(--radius-sm);
  font-size: 0.8rem;
}

.alert-success-box {
  background: var(--emerald-soft);
  border: 1px solid var(--emerald-border);
  color: var(--emerald-text);
  padding: 0.6rem 0.85rem;
  border-radius: var(--radius-sm);
  font-size: 0.8rem;
}
</style>
