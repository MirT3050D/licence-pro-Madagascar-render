<template>
  <div class="dashboard-view">
    <!-- Header with Title & Refresh -->
    <div class="dashboard-header">
      <div>
        <h1 class="text-xl font-bold">Tableau de bord</h1>
        <p class="text-muted text-sm">Performance des ventes et trésorerie en temps réel</p>
      </div>
      <div class="header-actions">
        <button @click="loadDashboard" class="btn btn-secondary btn-sm" :disabled="loading">
          <RefreshCw :size="16" :class="{ 'spin-icon': loading }" />
          <span>Actualiser</span>
        </button>
      </div>
    </div>

    <!-- BARRE DE FILTRES DU TABLEAU DE BORD -->
    <div class="dashboard-filter-bar card">
      <div class="dash-filters-row">
        <!-- 1. FILTRE VENDEUR / USER-AFFILIÉ (Mise en avant) -->
        <div class="filter-group-dash filter-vendor-dash">
          <label class="filter-label-dash">
            <Users :size="14" class="text-primary" />
            <span>Vendeur / Affilié</span>
          </label>
          <div class="vendor-input-group">
            <SearchableSelect
              v-model="filters.vendeur"
              :options="vendorFilterOptions"
              placeholder="👥 Toute l'équipe (Global)"
              search-placeholder="Rechercher un vendeur..."
              compact
              @change="loadDashboard"
            />
            <button
              v-if="user?.id"
              type="button"
              @click="toggleMyDashboard"
              class="btn btn-xs btn-my-shortcut"
              :class="filters.vendeur === user.id ? 'btn-primary' : 'btn-secondary'"
              title="Filtrer sur mon compte uniquement"
            >
              <Zap :size="12" />
              <span>Moi</span>
            </button>
          </div>
        </div>

        <!-- 2. PÉRIODE RAPIDE -->
        <div class="filter-group-dash">
          <label class="filter-label-dash">
            <Calendar :size="14" class="text-primary" />
            <span>Période</span>
          </label>
          <div class="dash-period-presets">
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
              Dates...
            </button>
          </div>
        </div>

        <!-- Dates personnalisées -->
        <div v-if="filters.periode === 'custom'" class="filter-group-dash custom-dates-group">
          <label class="filter-label-dash">
            <span>Intervalle de dates</span>
          </label>
          <div class="dash-date-inputs">
            <input
              v-model="filters.date_debut"
              @change="onCustomDateChange"
              type="date"
              class="form-input date-input-dash"
            />
            <span class="sep">-</span>
            <input
              v-model="filters.date_fin"
              @change="onCustomDateChange"
              type="date"
              class="form-input date-input-dash"
            />
          </div>
        </div>

        <!-- 3. MODE DE PAIEMENT (MULTI-SÉLECTION) -->
        <div class="filter-group-dash">
          <label class="filter-label-dash">
            <CreditCard :size="14" class="text-primary" />
            <span>Paiement</span>
          </label>
          <MultiSelectDropdown
            v-model="filters.methodes_paiement"
            :options="paymentMethodOptions"
            label="Paiements"
            placeholder="💳 Tous règlements"
            :icon="CreditCard"
            compact
            @change="loadDashboard"
          />
        </div>

        <!-- 4. CLIENT -->
        <div class="filter-group-dash filter-client-dash">
          <label class="filter-label-dash">
            <User :size="14" class="text-primary" />
            <span>Client</span>
          </label>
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
          <label class="filter-label-dash">
            <Globe :size="14" class="text-primary" />
            <span>Provenance</span>
          </label>
          <MultiSelectDropdown
            v-model="filters.provenances"
            :options="provenanceOptions"
            label="Provenances"
            placeholder="🌐 Toutes provenances"
            :icon="Globe"
            compact
            @change="loadDashboard"
          />
        </div>

        <!-- Reset Button -->
        <div class="filter-group-dash reset-group" v-if="hasActiveFilters">
          <button @click="resetFilters" type="button" class="btn btn-secondary btn-sm" title="Réinitialiser">
            <RotateCcw :size="14" />
            <span>Réinitialiser</span>
          </button>
        </div>
      </div>

      <!-- Quick Provenance Chips Bar on Dashboard -->
      <div v-if="provenancesList.length > 0" class="dash-provenance-chips-bar">
        <div class="quick-bar-label">
          <Globe :size="13" class="text-primary" />
          <span>Canaux rapides :</span>
        </div>
        <div class="quick-chips-scroll custom-scroll">
          <button
            type="button"
            class="prov-chip-btn"
            :class="{ 'active-all': filters.provenances.length === 0 }"
            @click="clearProvenancesFilter"
            title="Toutes les provenances"
          >
            🌐 Toutes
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

      <!-- Bandeau récapitulatif des filtres appliqués -->
      <div v-if="hasActiveFilters" class="dash-active-filters-bar">
        <span class="text-xs text-muted">Données actuellement filtrées par :</span>
        <span v-if="activeVendorName" class="filter-pill">
          Vendeur : <strong>{{ activeVendorName }}</strong>
          <button type="button" @click="filters.vendeur = ''; loadDashboard()" class="pill-remove-btn"><X :size="11" /></button>
        </span>
        <span v-if="activeClientName" class="filter-pill">
          Client : <strong>{{ activeClientName }}</strong>
          <button type="button" @click="filters.client = ''; loadDashboard()" class="pill-remove-btn"><X :size="11" /></button>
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
          <button type="button" @click="removeProvenanceFilter(pId)" class="pill-remove-btn"><X :size="11" /></button>
        </span>
        <span
          v-for="mId in filters.methodes_paiement"
          :key="'dm-' + mId"
          class="filter-pill"
        >
          Règlement : <strong>{{ getPaymentMethodLabel(mId) }}</strong>
          <button type="button" @click="removePaymentFilter(mId)" class="pill-remove-btn"><X :size="11" /></button>
        </span>
        <span v-if="filters.periode !== 'all'" class="filter-pill">
          Période : <strong>{{ activePeriodLabel }}</strong>
          <button type="button" @click="setPeriodPreset('all')" class="pill-remove-btn"><X :size="11" /></button>
        </span>
      </div>
    </div>

    <!-- Espace Spécial Gestionnaire de Communauté (Bannière héro) -->
    <div v-if="isCommunityManager" class="card cm-banner-card animate-fade">
      <div class="cm-banner-left">
        <div class="cm-badge-icon">
          <Award :size="28" />
        </div>
        <div>
          <div class="cm-role-pill">Espace Gestionnaire de Communauté</div>
          <h2 class="cm-banner-title">Tableau de Bord & Commissions</h2>
          <p class="cm-banner-desc">
            Commission directe de <strong>{{ data?.commission_cm?.config?.taux_commission || 20 }}%</strong> sur la marge brute réalisée sur vos canaux d'acquisition (Facebook, WhatsApp...).
          </p>
        </div>
      </div>
      <div class="cm-banner-right">
        <div class="cm-hero-stat">
          <span class="cm-hero-label">Ma Commission Réalisée</span>
          <span class="cm-hero-val text-indigo">{{ formatCurrency(data?.commission_cm?.commission_due || 0) }}</span>
          <span class="cm-hero-sub">{{ data?.commission_cm?.nb_ventes || 0 }} vente(s) éligible(s)</span>
        </div>
      </div>
    </div>

    <!-- KPI Cards Row -->
    <div class="kpi-grid">
      <!-- Chiffre d'affaires -->
      <div class="card kpi-card">
        <div class="kpi-header">
          <span class="kpi-title">Chiffre d'Affaires</span>
          <div class="kpi-icon-box icon-primary">
            <DollarSign :size="22" />
          </div>
        </div>
        <div class="kpi-value">{{ formatCurrency(data?.kpis?.chiffre_affaires || 0) }}</div>
        <div class="kpi-subtext">
          <span class="badge badge-primary">Volume encaissé</span>
        </div>
      </div>

      <!-- Marge Nette -->
      <div class="card kpi-card">
        <div class="kpi-header">
          <span class="kpi-title">Marge Nette Estimée</span>
          <div class="kpi-icon-box icon-emerald">
            <TrendingUp :size="22" />
          </div>
        </div>
        <div class="kpi-value text-emerald">{{ formatCurrency(data?.kpis?.marge_nette || 0) }}</div>
        <div class="kpi-subtext">
          <span class="badge badge-success">Bénéfice brut</span>
        </div>
      </div>

      <!-- Nombre de Ventes -->
      <div class="card kpi-card">
        <div class="kpi-header">
          <span class="kpi-title">Nombre de Ventes</span>
          <div class="kpi-icon-box icon-amber">
            <ShoppingCart :size="22" />
          </div>
        </div>
        <div class="kpi-value">{{ data?.kpis?.nombre_ventes || 0 }}</div>
        <div class="kpi-subtext">
          <span class="badge badge-warning">Transactions</span>
        </div>
      </div>

      <!-- Commission Gestionnaire de Communauté (20% sur marge) -->
      <div v-if="isSuperAdmin || isCommunityManager" class="card kpi-card kpi-card-cm">
        <div class="kpi-header">
          <span class="kpi-title">Commission Gestionnaire</span>
          <div class="kpi-icon-box icon-cm">
            <Award :size="22" />
          </div>
        </div>
        <div class="kpi-value text-indigo">{{ formatCurrency(data?.commission_cm?.commission_due || 0) }}</div>
        <div class="kpi-subtext flex justify-between items-center">
          <span class="badge badge-indigo">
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

      <!-- Commission Media Buyer (Historique avant oct 2026 si existante) -->
      <div v-if="(isSuperAdmin || isMediaBuyer) && (data?.commission_media_buyer?.commission_due > 0)" class="card kpi-card kpi-card-mb">
        <div class="kpi-header">
          <span class="kpi-title">Commission Media Buyer</span>
          <div class="kpi-icon-box icon-purple">
            <Target :size="22" />
          </div>
        </div>
        <div class="kpi-value text-purple">{{ formatCurrency(data?.commission_media_buyer?.commission_due || 0) }}</div>
        <div class="kpi-subtext">
          <span class="badge badge-purple">Historique MB</span>
        </div>
      </div>

      <!-- REVENU NET ADMIN (Marge - Commission CM) -->
      <div v-if="isSuperAdmin" class="card kpi-card kpi-card-net-admin">
        <div class="kpi-header">
          <span class="kpi-title">Revenu Net Entreprise</span>
          <div class="kpi-icon-box icon-luxury">
            <Wallet :size="22" />
          </div>
        </div>
        <div class="kpi-value text-luxury">{{ formatCurrency(data?.admin_finance?.revenu_net ?? data?.kpis?.revenu_net ?? 0) }}</div>
        <div class="kpi-subtext">
          <span class="badge badge-luxury" title="Formule : Marge Nette - Commission Gestionnaire">
            💎 Marge - Commission CM
          </span>
        </div>
      </div>
    </div>

    <!-- SECTION BILAN FINANCIER & REVENU NET ADMINISTRATEUR (ADMIN UNIQUEMENT) -->
    <div class="card admin-finance-section animate-fade" v-if="isSuperAdmin">
      <div class="af-header">
        <div class="af-header-title-wrap">
          <div class="af-icon-badge">
            <Wallet :size="22" />
          </div>
          <div>
            <div class="af-title-row">
              <h3 class="af-title">Bilan Financier & Revenu Net Administrateur</h3>
              <span class="badge badge-luxury">Formule : Marge Nette - Commission CM</span>
            </div>
            <p class="text-xs text-muted">
              Décomposition du résultat financier net réel pour la période et les filtres sélectionnés.
            </p>
          </div>
        </div>
        <div class="af-header-actions">
          <button
            type="button"
            class="btn btn-primary btn-sm btn-sheet-sync"
            :disabled="isSyncingSheet"
            @click="syncGoogleSheet"
            title="Envoyer le revenu net calculé (déduit de la commission) vers Google Sheet"
          >
            <FileSpreadsheet :size="15" />
            <span>{{ isSyncingSheet ? 'Envoi...' : 'Sync Google Sheet' }}</span>
          </button>
          <button
            type="button"
            class="btn btn-secondary btn-sm"
            @click="openCmConfigModal"
            title="Paramétrer les règles de la commission Gestionnaire de Communauté"
          >
            <Sliders :size="15" />
            <span>Règles Commission CM</span>
          </button>
        </div>
      </div>

      <!-- Waterfall Formula Grid -->
      <div class="af-waterfall-grid">
        <!-- 1. Marge Nette (Bénéfice brut) -->
        <div class="af-card step-marge">
          <div class="af-step-label">1. MARGE NETTE VENTES</div>
          <div class="af-step-val text-emerald">+ {{ formatCurrency(data?.kpis?.marge_nette || 0) }}</div>
          <div class="af-step-sub text-muted">Bénéfice brut (CA - Achats)</div>
        </div>

        <div class="af-operator" title="Moins commission Gestionnaire">
          <Minus :size="18" class="text-indigo" />
        </div>

        <!-- 2. Commission Gestionnaire de Communauté -->
        <div class="af-card step-cm">
          <div class="af-step-label">2. COMMISSION GESTIONNAIRE</div>
          <div class="af-step-val text-indigo">- {{ formatCurrency(data?.commission_cm?.commission_due || 0) }}</div>
          <div class="af-step-sub text-muted">
            {{ data?.commission_cm?.nb_ventes || 0 }} vente(s) • {{ data?.commission_cm?.config?.taux_commission || 20 }}% marge
          </div>
        </div>

        <!-- 3. Commission Media Buyer si applicable -->
        <template v-if="(data?.commission_media_buyer?.commission_due || 0) > 0">
          <div class="af-operator" title="Moins commission media buyer">
            <Minus :size="18" class="text-purple" />
          </div>

          <div class="af-card step-mb">
            <div class="af-step-label">3. COMMISSION MEDIA BUYER</div>
            <div class="af-step-val text-purple">- {{ formatCurrency(data?.commission_media_buyer?.commission_due || 0) }}</div>
            <div class="af-step-sub text-muted">Historique Media Buyer</div>
          </div>
        </template>

        <div class="af-operator" title="Égale le revenu net admin">
          <Equal :size="18" class="text-cyan" />
        </div>

        <!-- 4. Revenu Net Admin -->
        <div class="af-card step-net">
          <div class="af-step-label">3. REVENU NET ADMINISTRATEUR</div>
          <div class="af-step-val text-luxury">= {{ formatCurrency(data?.admin_finance?.revenu_net ?? data?.kpis?.revenu_net ?? 0) }}</div>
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
            <Award :size="22" />
          </div>
          <div>
            <div class="cm-title-row">
              <h3 class="cm-title">Détail des Ventes & Commissions Gestionnaire</h3>
              <span class="badge badge-indigo">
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
                Règle actuelle : <strong>{{ data.commission_cm.config.nom || 'Gestionnaire' }}</strong> •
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
            <Sliders :size="15" />
            <span>Règles & Historique CM</span>
          </button>
        </div>
      </div>

      <!-- Récapitulatif par règle CM si plusieurs règles s'appliquent sur la période -->
      <div v-if="(data?.commission_cm?.applied_rules?.length || 0) > 1" class="cm-applied-rules-strip">
        <div v-for="ar in data.commission_cm.applied_rules" :key="ar.id" class="cm-applied-rule-chip">
          <div class="cm-ar-top">
            <span class="cm-ar-name">{{ ar.nom }}</span>
            <span class="badge badge-indigo">{{ ar.taux_commission }}%</span>
          </div>
          <div class="cm-ar-period text-xs text-muted">
            {{ formatCmPeriod(ar.date_debut, ar.date_fin) }}
          </div>
          <div class="cm-ar-stats">
            <span class="text-xs text-muted">{{ ar.nb_ventes }} vente(s)</span>
            <span class="font-mono font-bold text-indigo">{{ formatCurrency(ar.commission_due) }}</span>
          </div>
        </div>
      </div>

      <div v-if="data?.commission_cm?.details?.length" class="table-responsive">
        <table class="table cm-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Client</th>
              <th>Canal</th>
              <th>Produit</th>
              <th v-if="(data?.commission_cm?.rules?.length || 0) > 1">Règle CM</th>
              <th class="text-center">Qté</th>
              <th class="text-right">Prix Vente</th>
              <th class="text-right">Marge Brute</th>
              <th class="text-right font-bold text-indigo">Commission</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="l in data.commission_cm.details" :key="l.id">
              <td class="text-xs text-muted">{{ l.date }}</td>
              <td class="font-medium">{{ l.client }}</td>
              <td>
                <span class="badge badge-provenance" :style="getProvenanceStyle(l.provenance)">
                  {{ l.provenance }}
                </span>
              </td>
              <td>{{ l.produit }}</td>
              <td v-if="(data?.commission_cm?.rules?.length || 0) > 1" class="text-xs">
                <span class="badge badge-indigo">{{ l.rule_nom || 'CM' }} ({{ l.taux }}%)</span>
              </td>
              <td class="text-center font-mono">{{ l.quantite }}</td>
              <td class="text-right font-mono">{{ formatCurrency(l.prix_unitaire * l.quantite) }}</td>
              <td class="text-right font-mono text-emerald">+ {{ formatCurrency(l.marge) }}</td>
              <td class="text-right font-mono font-bold text-indigo">
                + {{ formatCurrency(l.commission) }}
                <span v-if="(data?.commission_cm?.rules?.length || 0) <= 1" class="text-xs text-muted">({{ l.taux ?? data?.commission_cm?.taux ?? 20 }}%)</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else class="empty-state-p3 text-center text-muted text-sm py-4">
        Aucune vente éligible enregistrée sur cette période pour la commission gestionnaire.
      </div>
    </div>

    <!-- SECTION DÉTAILLÉE COMMISSION MEDIA BUYER -->
    <div class="card media-buyer-section" v-if="(isSuperAdmin || isMediaBuyer) && data?.commission_media_buyer">
      <div class="mb-section-header">
        <div class="mb-header-title-wrap">
          <div class="mb-icon-badge">
            <Megaphone :size="22" />
          </div>
          <div>
            <div class="mb-title-row">
              <h3 class="mb-title">Suivi Commission Media Buyer</h3>
              <div class="provenance-tags">
                <span class="prov-tag-label">Provenances éligibles :</span>
                <span
                  v-for="prov in (data?.commission_media_buyer?.config?.provenances || [])"
                  :key="prov.id"
                  class="badge badge-prov"
                >
                  🌐 {{ prov.label }}
                </span>
                <span v-if="!data?.commission_media_buyer?.config?.provenances?.length" class="text-xs text-muted">
                  Aucune configurée
                </span>
              </div>
            </div>
            <p class="text-xs text-muted mb-rules-summary">
              Règles : 
              <strong class="text-primary">{{ data?.commission_media_buyer?.config?.regle_ca || 10 }}% sur le CA</strong> pour les ventes à marge &gt; {{ data?.commission_media_buyer?.config?.seuil_marge || 40 }}% (strict sup) • 
              <strong class="text-emerald">{{ data?.commission_media_buyer?.config?.regle_benefice || 30 }}% sur le bénéfice</strong> pour les ventes à marge &le; {{ data?.commission_media_buyer?.config?.seuil_marge || 40 }}%
            </p>
          </div>
        </div>
        <button
          v-if="isSuperAdmin"
          @click="openCommissionConfigModal"
          class="btn btn-secondary btn-sm btn-config-mb"
          title="Modifier les taux, le coût publicitaire et les provenances"
        >
          <Sliders :size="15" />
          <span>Configurer règles</span>
        </button>
      </div>

      <!-- MB Content Grid: Jauge à gauche, Décomposition à droite -->
      <div class="mb-content-grid">
        <!-- Colonne 1: Amortissement du Coût Publicitaire -->
        <div class="mb-box mb-spend-box">
          <div class="mb-box-header">
            <span class="mb-box-title">Amortissement du Coût Publicitaire</span>
            <span
              :class="data?.commission_media_buyer?.statut?.seuil_atteint ? 'badge badge-success' : 'badge badge-warning'"
            >
              {{ data?.commission_media_buyer?.statut?.seuil_atteint ? '✓ Rentabilisé' : '⏳ Amortissement en cours' }}
            </span>
          </div>

          <div class="mb-progress-block">
            <div class="mb-progress-info">
              <span class="text-sm">
                Généré ({{ data?.commission_media_buyer?.statut?.base_recouvrement_label }}) :
                <strong class="text-cyan">{{ formatCurrency(data?.commission_media_buyer?.statut?.recouvrement_actuel || 0) }}</strong>
              </span>
              <span class="text-sm">
                Coût publicité :
                <strong>{{ formatCurrency(data?.commission_media_buyer?.statut?.cout_pub || 0) }}</strong>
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
              <span>Progression : <strong>{{ data?.commission_media_buyer?.statut?.progression_recouvrement || 0 }}%</strong></span>
              <span v-if="!data?.commission_media_buyer?.statut?.seuil_atteint" class="text-amber">
                Reste à amortir : <strong>{{ formatCurrency(data?.commission_media_buyer?.statut?.reste_a_recouvrir || 0) }}</strong>
              </span>
              <span v-else class="text-emerald">
                ✓ Seuil dépassé de {{ formatCurrency((data?.commission_media_buyer?.statut?.recouvrement_actuel || 0) - (data?.commission_media_buyer?.statut?.cout_pub || 0)) }}
              </span>
            </div>
          </div>

          <div class="mb-notice" :class="data?.commission_media_buyer?.statut?.seuil_atteint ? 'notice-success' : 'notice-warning'">
            <div v-if="data?.commission_media_buyer?.statut?.seuil_atteint">
              🎉 <strong>Compteur actif (Option 2) :</strong> Le coût de publicité a été intégralement remboursé. Les commissions sont calculées uniquement sur les ventes excédentaires au-delà de ce coût (<strong>{{ formatCurrency(data?.commission_media_buyer?.commission_due || 0) }}</strong> débloqués).
            </div>
            <div v-else>
              ⚠️ <strong>Compteur bloqué à 0 Ar :</strong> Le coût publicitaire de 
              <strong>{{ formatCurrency(data?.commission_media_buyer?.statut?.cout_pub || 0) }}</strong> doit d'abord être totalement remboursé. Le compteur de commission démarrera dès dépassement de ce seuil.
            </div>
          </div>
        </div>

        <!-- Colonne 2: Décomposition par règle -->
        <div class="mb-box mb-rules-box">
          <div class="mb-box-header">
            <span class="mb-box-title">Commissions sur les ventes excédentaires</span>
            <span class="text-xs text-muted">
              {{ data?.commission_media_buyer?.nb_articles_eligible || 0 }} article(s) éligible(s)
            </span>
          </div>

          <div class="rules-cards-stack">
            <!-- Règle 1: Marge > seuil -->
            <div class="rule-detail-card card-marge-haute">
              <div class="rule-card-top">
                <span class="rule-tag tag-cyan">Produits marge &gt; {{ data?.commission_media_buyer?.config?.seuil_marge || 40 }}%</span>
                <span class="rule-pct">{{ data?.commission_media_buyer?.config?.regle_ca || 10 }}% sur CA excédentaire</span>
              </div>
              <div class="rule-card-body">
                <div class="rule-stat">
                  <span class="lbl">CA commissionné (après pub) :</span>
                  <span class="val">{{ formatCurrency(data?.commission_media_buyer?.details?.marge_haute?.base_ca || 0) }}</span>
                </div>
                <div class="rule-stat">
                  <span class="lbl">Commission :</span>
                  <span class="val text-cyan font-bold">+{{ formatCurrency(data?.commission_media_buyer?.details?.marge_haute?.commission || 0) }}</span>
                </div>
              </div>
            </div>

            <!-- Règle 2: Marge <= seuil -->
            <div class="rule-detail-card card-marge-basse">
              <div class="rule-card-top">
                <span class="rule-tag tag-emerald">Produits marge &le; {{ data?.commission_media_buyer?.config?.seuil_marge || 40 }}%</span>
                <span class="rule-pct">{{ data?.commission_media_buyer?.config?.regle_benefice || 30 }}% sur Bénéfice excédentaire</span>
              </div>
              <div class="rule-card-body">
                <div class="rule-stat">
                  <span class="lbl">Bénéfice commissionné (après pub) :</span>
                  <span class="val">{{ formatCurrency(data?.commission_media_buyer?.details?.marge_basse?.base_benefice || 0) }}</span>
                </div>
                <div class="rule-stat">
                  <span class="lbl">Commission :</span>
                  <span class="val text-emerald font-bold">+{{ formatCurrency(data?.commission_media_buyer?.details?.marge_basse?.commission || 0) }}</span>
                </div>
              </div>
            </div>

            <!-- Total Bar -->
            <div class="rule-total-bar">
              <span class="total-lbl">Commission Media Buyer Débloquée :</span>
              <span class="total-val" :class="data?.commission_media_buyer?.statut?.seuil_atteint ? 'text-purple' : 'text-muted-strikethrough'">
                {{ formatCurrency(data?.commission_media_buyer?.commission_due || 0) }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Charts Row -->
    <div class="charts-grid">
      <!-- Sales Evolution Chart -->
      <div class="card chart-card">
        <div class="chart-header">
          <h3>Évolution des Ventes</h3>
          <span class="text-muted text-xs">Fréquence par date</span>
        </div>
        <div class="chart-container" v-if="salesChartData.labels.length">
          <Line :data="salesChartData" :options="lineChartOptions" />
        </div>
        <div v-else class="chart-empty">
          <p>Aucune donnée de vente pour ces critères.</p>
        </div>
      </div>

      <!-- Payment Methods Distribution Chart -->
      <div class="card chart-card">
        <div class="chart-header">
          <h3>Méthodes de Paiement</h3>
          <span class="text-muted text-xs">Répartition des règlements</span>
        </div>
        <div class="chart-container doughnut-container" v-if="paymentChartData.labels.length">
          <Doughnut :data="paymentChartData" :options="doughnutChartOptions" />
        </div>
        <div v-else class="chart-empty">
          <p>Aucune transaction enregistrée.</p>
        </div>
      </div>
    </div>

    <!-- Bottom Row: Top Products & Sellers Leaderboard -->
    <div class="bottom-grid">
      <!-- Top 5 Products -->
      <div class="card">
        <div class="section-title-box dash-section-header">
          <div class="title-with-icon">
            <Package :size="20" class="text-primary" />
            <h3>Top Produits</h3>
            <span class="badge badge-neutral badge-xs">{{ sortedFilteredProducts.length }}</span>
          </div>

          <!-- Tools: Search + Sort toggles -->
          <div class="table-tools-row">
            <div class="table-search-box">
              <Search :size="13" class="search-ic text-muted" />
              <input
                v-model="productSearch"
                type="text"
                placeholder="Filtrer produit..."
                class="table-search-input"
              />
              <button v-if="productSearch" @click="productSearch = ''" class="btn-clear-search-sm">✕</button>
            </div>
            <div class="top-prod-sort-btns">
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
                title="Trier par volume vendu"
              >
                Par Quantité
              </button>
            </div>
          </div>
        </div>

        <div v-if="sortedFilteredProducts.length" class="top-products-list">
          <div v-for="(prod, idx) in sortedFilteredProducts" :key="prod.produit__id" class="product-item">
            <div class="prod-rank">{{ idx + 1 }}</div>
            <div class="prod-info">
              <span class="prod-name">{{ prod.produit__nom }}</span>
              <span class="prod-ca">{{ formatCurrency(prod.total_ca) }}</span>
            </div>
            <div class="prod-sales-badge">
              <span>{{ prod.total_quantite }} vendus</span>
            </div>
          </div>
        </div>
        <div v-else class="text-muted text-sm py-4 text-center">
          {{ productSearch ? `Aucun produit trouvé pour "${productSearch}".` : 'Aucun produit vendu pour ces critères.' }}
        </div>
      </div>

      <!-- Sellers Points Leaderboard -->
      <div class="card">
        <div class="section-title-box dash-section-header">
          <div class="title-with-icon">
            <Award :size="20" class="text-amber" />
            <h3>Classement des Vendeurs</h3>
            <span class="badge badge-neutral badge-xs">{{ filteredSellers.length }} commercial(aux)</span>
          </div>

          <!-- Search & Controls for Leaderboard -->
          <div class="table-tools-row">
            <div class="table-search-box">
              <Search :size="13" class="search-ic text-muted" />
              <input
                v-model="sellerSearch"
                type="text"
                placeholder="Rechercher vendeur..."
                class="table-search-input"
              />
              <button v-if="sellerSearch" @click="sellerSearch = ''" class="btn-clear-search-sm">✕</button>
            </div>
          </div>
        </div>

        <div class="table-container">
          <table class="data-table">
            <thead>
              <tr>
                <th class="cursor-pointer select-none" @click="toggleSellerSort('rank')">
                  <div class="th-sort-wrap">
                    <span>Rang</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="cursor-pointer select-none" @click="toggleSellerSort('name')">
                  <div class="th-sort-wrap">
                    <span>Vendeur / Affilié</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="cursor-pointer select-none" @click="toggleSellerSort('ca')">
                  <div class="th-sort-wrap">
                    <span>Chiffre d'Affaires</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="cursor-pointer select-none" @click="toggleSellerSort('sales')">
                  <div class="th-sort-wrap">
                    <span>Ventes</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th class="cursor-pointer select-none" @click="toggleSellerSort('points')">
                  <div class="th-sort-wrap">
                    <span>Habilitation</span>
                    <ArrowUpDown :size="12" class="sort-icon" />
                  </div>
                </th>
                <th style="text-align: right;">Action</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(vendeur, idx) in sortedFilteredSellers" :key="vendeur.id">
                <td>
                  <span class="rank-pill" :class="'rank-' + (vendeur.originalRank || idx + 1)">#{{ vendeur.originalRank || idx + 1 }}</span>
                </td>
                <td>
                  <div class="font-bold">{{ vendeur.nom_complet }}</div>
                  <div class="text-xs text-muted">{{ vendeur.email }}</div>
                </td>
                <td>
                  <span class="font-bold text-emerald">{{ formatCurrency(vendeur.chiffre_affaires) }}</span>
                </td>
                <td>{{ vendeur.nombre_ventes }}</td>
                <td>
                  <span class="badge" :class="vendeur.points >= 50 ? 'badge-primary' : 'badge-neutral'">
                    {{ vendeur.role }} ({{ vendeur.points }} pts)
                  </span>
                </td>
                <td style="text-align: right;">
                  <router-link
                    :to="'/ventes?vendeur=' + vendeur.id"
                    class="btn btn-secondary btn-xs"
                    title="Voir les ventes de ce vendeur"
                  >
                    <span>Ventes ➔</span>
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

    <!-- MODAL DE CONFIGURATION COMMISSION MEDIA BUYER (ADMIN UNIQUEMENT) -->
    <div v-if="showConfigModal && isSuperAdmin" class="modal-backdrop" @click.self="showConfigModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <div class="flex items-center gap-2">
            <Sliders :size="18" class="text-primary" />
            <h3 class="font-bold text-base">Configuration Commission Media Buyer</h3>
          </div>
          <button @click="showConfigModal = false" class="btn-close" type="button">
            <X :size="18" />
          </button>
        </div>

        <form @submit.prevent="saveCommissionConfig" class="modal-body">
          <div class="form-group mb-3">
            <label class="form-label">Coût publicité / Budget publicitaire (Ar)</label>
            <input
              v-model.number="configForm.cout_pub"
              type="number"
              step="any"
              min="0"
              class="form-input"
              placeholder="Ex: 500000"
              required
            />
            <span class="form-help text-xs text-muted">
              Le compteur de commission démarre uniquement une fois ce montant rentabilisé.
            </span>
          </div>

          <div class="form-row-2 mb-3">
            <div class="form-group">
              <label class="form-label">Taux com sur CA si marge &gt; seuil (%)</label>
              <input
                v-model.number="configForm.regle_ca"
                type="number"
                step="0.1"
                min="0"
                max="100"
                class="form-input"
                required
              />
              <span class="text-xs text-muted">Actuellement : 10%</span>
            </div>
            <div class="form-group">
              <label class="form-label">Taux com sur Bénéfice si marge &le; seuil (%)</label>
              <input
                v-model.number="configForm.regle_benefice"
                type="number"
                step="0.1"
                min="0"
                max="100"
                class="form-input"
                required
              />
              <span class="text-xs text-muted">Actuellement : 30%</span>
            </div>
          </div>

          <div class="form-row-2 mb-3">
            <div class="form-group">
              <label class="form-label">Seuil de marge bénéficiaire (%)</label>
              <input
                v-model.number="configForm.seuil_marge"
                type="number"
                step="0.1"
                min="0"
                max="100"
                class="form-input"
                required
              />
              <span class="text-xs text-muted">Strictement supérieur (Actuellement : 40%)</span>
            </div>
            <div class="form-group">
              <label class="form-label">Base de rentabilisation du coût pub</label>
              <select v-model="configForm.base_recouvrement" class="form-select">
                <option value="benefice">Bénéfice brut (Recommandé)</option>
                <option value="ca">Chiffre d'affaires</option>
              </select>
              <span class="text-xs text-muted">Montant généré servant à amortir le coût pub</span>
            </div>
          </div>

          <div class="form-group mb-3">
            <label class="form-label">Provenances éligibles aux commissions</label>
            <div class="provenances-checkbox-grid">
              <label
                v-for="prov in provenancesList"
                :key="prov.id"
                class="prov-checkbox-label"
              >
                <input
                  type="checkbox"
                  :value="prov.id"
                  v-model="configForm.provenances"
                />
                <span>{{ prov.label }}</span>
              </label>
            </div>
            <span class="text-xs text-muted">Seules les ventes issues de ces provenances génèrent des commissions (ex: Facebook, WhatsApp).</span>
          </div>

          <div v-if="configError" class="alert alert-danger mb-3">
            {{ configError }}
          </div>

          <div class="modal-footer">
            <button @click="showConfigModal = false" type="button" class="btn btn-secondary">
              Annuler
            </button>
            <button type="submit" class="btn btn-primary" :disabled="savingConfig">
              <span v-if="savingConfig">Enregistrement...</span>
              <span v-else>Enregistrer les paramètres</span>
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL DE CONFIGURATION & HISTORIQUE COMMISSION GESTIONNAIRE DE COMMUNAUTÉ (ADMIN UNIQUEMENT) -->
    <div v-if="showCmConfigModal && isSuperAdmin" class="modal-backdrop" @click.self="showCmConfigModal = false">
      <div class="modal-card modal-card-cm">
        <div class="modal-header">
          <div class="flex items-center gap-2">
            <Award :size="18" class="text-indigo" />
            <h3 class="font-bold text-base">Règles & Historique Commission CM</h3>
          </div>
          <button @click="showCmConfigModal = false" class="btn-close" type="button">
            <X :size="18" />
          </button>
        </div>

        <div class="modal-body cm-modal-body">
          <!-- Liste / Historique des règles -->
          <div class="cm-rules-history-section">
            <div class="cm-rules-history-header">
              <div class="flex items-center gap-2">
                <History :size="15" class="text-indigo" />
                <span class="font-semibold text-sm">Historique des règles ({{ cmRulesList.length }})</span>
              </div>
              <button type="button" class="btn btn-primary btn-xs" @click="startNewCmRule">
                <Plus :size="14" />
                <span>Nouvelle règle CM</span>
              </button>
            </div>

            <div v-if="loadingCmRules" class="text-xs text-muted py-3 text-center">
              Chargement des règles...
            </div>
            <div v-else-if="cmRulesList.length === 0" class="text-xs text-muted py-3 text-center">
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
                    <span class="badge badge-indigo">{{ rule.taux_commission }}%</span>
                  </div>
                  <div class="cm-rule-item-meta text-xs text-muted">
                    <span>{{ formatCmPeriod(rule.date_debut, rule.date_fin) }}</span>
                    <span>•</span>
                    <span>{{ getRuleProvenancesLabel(rule) }}</span>
                  </div>
                </div>
                <div class="cm-rule-item-actions">
                  <button
                    type="button"
                    class="btn-icon-sm"
                    title="Modifier cette règle"
                    @click="editCmRule(rule)"
                  >
                    <Pencil :size="14" />
                  </button>
                  <button
                    type="button"
                    class="btn-icon-sm btn-icon-danger"
                    title="Supprimer cette règle"
                    :disabled="deletingCmRuleId === rule.id"
                    @click="deleteCmRule(rule)"
                  >
                    <Trash2 :size="14" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          <hr class="cm-modal-divider" />

          <!-- Formulaire Création / Édition -->
          <form @submit.prevent="saveCmConfig" class="cm-rule-form">
            <div class="cm-form-mode-banner">
              <span class="font-semibold text-sm">
                {{ editingCmRuleId ? `Modifier : ${cmConfigForm.nom || 'Règle #' + editingCmRuleId}` : 'Ajouter une nouvelle règle CM' }}
              </span>
              <span class="text-xs text-muted">
                {{ editingCmRuleId ? 'Pour clôturer cet ancien CM, renseignez une date de fin.' : 'Les anciennes règles restent conservées dans l\'historique.' }}
              </span>
            </div>

            <div class="form-row-2 mb-3">
              <div class="form-group">
                <label class="form-label">Nom / Libellé du CM</label>
                <input
                  v-model="cmConfigForm.nom"
                  type="text"
                  class="form-input"
                  placeholder="Ex: CM 1 - Sarah"
                />
                <span class="text-xs text-muted">Permet d'identifier facilement chaque CM dans l'historique</span>
              </div>

              <div class="form-group">
                <label class="form-label">Taux de commission sur marge (%)</label>
                <input
                  v-model.number="cmConfigForm.taux_commission"
                  type="number"
                  step="0.1"
                  min="0"
                  max="100"
                  class="form-input"
                  placeholder="20"
                  required
                />
                <span class="text-xs text-muted">Par défaut : 20% du bénéfice brut</span>
              </div>
            </div>

            <div class="form-row-2 mb-3">
              <div class="form-group">
                <label class="form-label">Date de début (à partir du)</label>
                <input
                  v-model="cmConfigForm.date_debut"
                  type="date"
                  class="form-input"
                  required
                />
                <span class="text-xs text-muted">Ventes prises en compte dès cette date incluse</span>
              </div>

              <div class="form-group">
                <div class="flex items-center justify-between">
                  <label class="form-label">Date de fin (jusqu'au)</label>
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
                  v-model="cmConfigForm.date_fin"
                  type="date"
                  :min="cmConfigForm.date_debut || undefined"
                  class="form-input"
                />
                <span class="text-xs text-muted">Optionnel — laisser vide si la règle est toujours en cours</span>
              </div>
            </div>

            <div class="form-group mb-3">
              <label class="form-label">Canaux d'acquisition / Provenances éligibles</label>
              <div class="provenances-checkbox-grid">
                <label
                  v-for="prov in provenancesList"
                  :key="prov.id"
                  class="prov-checkbox-label"
                >
                  <input
                    type="checkbox"
                    :value="prov.id"
                    v-model="cmConfigForm.provenances"
                  />
                  <span>{{ prov.label }}</span>
                </label>
              </div>
              <span class="text-xs text-muted">
                Cochez les canaux générant des commissions (ex: Facebook, WhatsApp). Aucun coché = tous les canaux.
              </span>
            </div>

            <div class="form-row-2 mb-3">
              <div class="form-group">
                <label class="form-label">Notes / Instructions</label>
                <input
                  v-model="cmConfigForm.notes"
                  type="text"
                  class="form-input"
                  placeholder="Ex: Commission 20% sur la marge Facebook/WhatsApp"
                />
              </div>

              <div class="form-group cm-active-toggle-group">
                <label class="form-label">Statut</label>
                <label class="cm-active-checkbox">
                  <input type="checkbox" v-model="cmConfigForm.is_active" />
                  <span>Règle active (prise en compte dans les calculs)</span>
                </label>
              </div>
            </div>

            <div v-if="cmConfigError" class="alert alert-danger mb-3">
              {{ cmConfigError }}
            </div>

            <div v-if="cmConfigSuccess" class="alert alert-success mb-3">
              {{ cmConfigSuccess }}
            </div>

            <div class="modal-footer">
              <button @click="showCmConfigModal = false" type="button" class="btn btn-secondary">
                Fermer
              </button>
              <button type="submit" class="btn btn-primary" :disabled="savingCmConfig">
                <span v-if="savingCmConfig">Enregistrement...</span>
                <span v-else>{{ editingCmRuleId ? 'Enregistrer les modifications' : 'Ajouter cette règle' }}</span>
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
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
  ChevronUp,
  ChevronDown,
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
} from '@lucide/vue'
import {
  Chart as ChartJS,
  Title,
  Tooltip,
  Legend,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
} from 'chart.js'
import { Line, Doughnut } from 'vue-chartjs'
import apiClient from '../api/client'
import { useAuth } from '../composables/useAuth'
import MultiSelectDropdown from '../components/MultiSelectDropdown.vue'
import SearchableSelect from '../components/SearchableSelect.vue'
import { getProvenanceStyle } from '../utils/provenanceHelper'

const { user, isSuperAdmin, isMediaBuyer, isCommunityManager } = useAuth()

// Register Chart.js elements
ChartJS.register(
  Title,
  Tooltip,
  Legend,
  BarElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement
)

const loading = ref(false)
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

// Search & Sort state for Dashboard components
const sellerSearch = ref('')
const sellerSortField = ref('rank') // 'rank', 'name', 'ca', 'sales', 'points'
const sellerSortDir = ref('asc') // 'asc' or 'desc'

const productSearch = ref('')
const topProdSort = ref('ca') // 'ca' or 'qty'

const vendorFilterOptions = computed(() => {
  const list = [{ id: '', label: "👥 Toute l'équipe (Global)" }]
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
      subtitle: c.numero || c.email || (c.provenance?.label ? `🌐 ${c.provenance.label}` : '')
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

const data = ref({
  kpis: { chiffre_affaires: 0, marge_nette: 0, nombre_ventes: 0, commission_cm: 0, commission_media_buyer: 0, revenu_net: 0 },
  admin_finance: null,
  commission_cm: null,
  commission_media_buyer: null,
  revenu_net: 0,
  evolution_ventes: [],
  repartition_paiements: [],
  top_produits: [],
  classement_vendeurs: []
})

const hasActiveFilters = computed(() => {
  return !!(
    filters.value.vendeur ||
    filters.value.periode !== 'all' ||
    filters.value.methodes_paiement?.length ||
    filters.value.client ||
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

// Options formatées pour MultiSelectDropdown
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
      dot: '#10b981',
      text: '#10b981'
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

function getProvenanceChipStyle(prov) {
  const isSelected = filters.value.provenances.includes(prov.id)
  const st = getProvenanceStyle(prov.label)
  if (isSelected) {
    return {
      backgroundColor: st.bg,
      borderColor: st.border,
      color: st.text,
      boxShadow: `0 0 10px ${st.border}`
    }
  }
  return {}
}

const activePeriodLabel = computed(() => {
  switch (filters.value.periode) {
    case 'today': return "Aujourd'hui"
    case '7d': return "7 derniers jours"
    case 'month': return "Ce mois-ci"
    case 'custom':
      if (filters.value.date_debut && filters.value.date_fin) {
        return `Du ${filters.value.date_debut} au ${filters.value.date_fin}`
      }
      return "Dates personnalisées"
    default: return ""
  }
})

// Line chart data
const salesChartData = computed(() => {
  const evols = data.value.evolution_ventes || []
  return {
    labels: evols.map(e => e.jour),
    datasets: [
      {
        label: 'Nombre de ventes',
        data: evols.map(e => e.nb_ventes),
        borderColor: '#00d2ff',
        backgroundColor: 'rgba(0, 210, 255, 0.18)',
        tension: 0.35,
        fill: true,
        pointBackgroundColor: '#00e5ff',
        pointRadius: 4,
      }
    ]
  }
})

const lineChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: { display: false }
  },
  scales: {
    x: {
      grid: { color: 'rgba(255, 255, 255, 0.05)' },
      ticks: { color: '#94a3b8', font: { size: 11 } }
    },
    y: {
      grid: { color: 'rgba(255, 255, 255, 0.05)' },
      ticks: { color: '#94a3b8', stepSize: 1, font: { size: 11 } }
    }
  }
}

// Doughnut chart data
const paymentChartData = computed(() => {
  const payments = data.value.repartition_paiements || []
  return {
    labels: payments.map(p => p.methode_paiement__label),
    datasets: [
      {
        data: payments.map(p => p.nb_ventes),
        backgroundColor: [
          '#00d2ff',
          '#10b981',
          '#f59e0b',
          '#0284c7',
          '#ec4899',
        ],
        borderWidth: 0,
      }
    ]
  }
})

const doughnutChartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      position: 'bottom',
      labels: { color: '#e2e8f0', padding: 15, font: { size: 12 } }
    }
  }
}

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
    // all
    filters.value.date_debut = ''
    filters.value.date_fin = ''
  }
  loadDashboard()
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
    const [uRes, mRes, cRes, pRes] = await Promise.all([
      apiClient.get('/auth/users/').catch(() => ({ data: [] })),
      apiClient.get('/ventes/methodes-paiement/').catch(() => ({ data: [] })),
      apiClient.get('/clients/').catch(() => ({ data: [] })),
      apiClient.get('/clients/provenances/').catch(() => ({ data: [] }))
    ])
    vendorsList.value = uRes.data.results || uRes.data || []
    paymentMethods.value = mRes.data.results || mRes.data || []
    clientsList.value = cRes.data.results || cRes.data || []
    provenancesList.value = pRes.data.results || pRes.data || []
  } catch (err) {
    console.error('Erreur chargement dépendances dashboard:', err)
  }
}

async function loadDashboard() {
  loading.value = true
  try {
    const params = {}
    if (filters.value.vendeur) params.vendeur = filters.value.vendeur
    if (filters.value.date_debut) params.date_debut = filters.value.date_debut
    if (filters.value.date_fin) params.date_fin = filters.value.date_fin
    if (filters.value.client) params.client = filters.value.client

    if (filters.value.provenances?.length) {
      params.provenances = filters.value.provenances.join(',')
    }
    if (filters.value.methodes_paiement?.length) {
      params.methodes_paiement = filters.value.methodes_paiement.join(',')
    }

    const res = await apiClient.get('/ventes/dashboard/', { params })
    data.value = res.data
  } catch (err) {
    console.error('Erreur chargement dashboard:', err)
  } finally {
    loading.value = false
  }
}

function formatCurrency(val) {
  const num = Number(val)
  if (isNaN(num)) return '0 Ar'
  return new Intl.NumberFormat('fr-MG').format(Math.round(num)) + ' Ar'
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
    return { label: 'Désactivée', badgeClass: 'badge-muted' }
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
  // Proposer intelligemment le lendemain de la dernière date_fin si disponible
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
    } else {
      const res = await apiClient.post('/ventes/commission-cm/rules/', payload)
      savedRule = res.data
      editingCmRuleId.value = savedRule.id
      cmConfigSuccess.value = 'Nouvelle règle CM ajoutée et conservée dans l\'historique.'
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
    await loadDashboard()
  } catch (err) {
    console.error('Erreur suppression règle CM:', err)
    cmConfigError.value = formatApiError(err)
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
    await loadDashboard()
  } catch (err) {
    console.error('Erreur sauvegarde config commission:', err)
    configError.value = err.response?.data?.error || err.message || 'Erreur lors de la sauvegarde.'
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
        const net = Number(lastMonth?.revenu_net || 0).toLocaleString('fr-FR')
        const count = res.data.synced_count || res.data.financials.length
        alert(`✓ Synchronisé avec Google Sheet avec succès !\n${count} mois synchronisés.\nMois courant (${lastMonth?.month}/${lastMonth?.year}) : ${net} Ar.`)
      } else {
        const net = Number(res.data?.financials?.revenu_net || 0).toLocaleString('fr-FR')
        const month = res.data?.sheet_response?.sheet || `${res.data?.financials?.month}/${res.data?.financials?.year}` || 'le mois'
        alert(`✓ Synchronisé avec Google Sheet avec succès !\nMontant : ${net} Ar envoyé pour ${month}.`)
      }
    } else if (res.data?.status === 'skipped') {
      alert(`⚠️ ${res.data?.message}\n\nVeuillez renseigner votre URL de webhook Google Sheet dans le fichier backend/.env (GOOGLE_SHEET_WEBHOOK_URL).`)
    } else {
      alert(`Erreur : ${res.data?.message || 'Échec de synchronisation Google Sheet'}`)
    }
  } catch (err) {
    const msg = err.response?.data?.message || err.message || 'Erreur lors de la synchronisation Google Sheet.'
    alert(`Erreur : ${msg}`)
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
  gap: 1.5rem;
}

.dashboard-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

/* DASHBOARD FILTERS TOOLBAR */
.dashboard-filter-bar {
  padding: 1.15rem 1.35rem;
  background: var(--gradient-card);
  border: 1px solid var(--border-card);
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.dash-filters-row {
  display: flex;
  align-items: flex-end;
  gap: 1.25rem;
  flex-wrap: wrap;
}

.filter-group-dash {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.filter-vendor-dash {
  flex: 1;
  min-width: 280px;
}

.vendor-input-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.select-dash-vendor {
  flex: 1;
  font-weight: 600;
  border-color: rgba(0, 210, 255, 0.4);
  background: rgba(6, 13, 25, 0.85);
}

.filter-label-dash {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
  color: var(--text-secondary);
  display: flex;
  align-items: center;
  gap: 0.35rem;
  letter-spacing: 0.04em;
}

.dash-period-presets {
  display: flex;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 0.2rem;
  gap: 0.2rem;
}

.dash-preset-btn {
  background: transparent;
  border: none;
  color: var(--text-secondary);
  padding: 0.4rem 0.65rem;
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: 4px;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.dash-preset-btn.active {
  background: var(--primary);
  color: #060d19;
  font-weight: 700;
}

.dash-date-inputs {
  display: flex;
  align-items: center;
  gap: 0.35rem;
}

.date-input-dash {
  width: 130px;
  font-size: 0.78rem;
  padding: 0.4rem 0.5rem;
}

.sep {
  color: var(--text-muted);
}

.select-dash {
  width: 175px;
}

.reset-group {
  margin-left: auto;
}

/* Quick Provenance Chips Bar on Dashboard */
.dash-provenance-chips-bar {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.55rem 0.85rem;
  background: rgba(0, 0, 0, 0.25);
  border-radius: var(--radius-md);
  border: 1px solid rgba(255, 255, 255, 0.05);
  overflow-x: auto;
}

.quick-bar-label {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.72rem;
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
  padding-bottom: 2px;
}

.prov-chip-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.3rem 0.65rem;
  border-radius: 9999px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: var(--text-secondary);
  font-size: 0.75rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.prov-chip-btn:hover {
  background: rgba(255, 255, 255, 0.09);
  color: #fff;
  border-color: rgba(255, 255, 255, 0.2);
}

.prov-chip-btn.active-all {
  background: var(--primary-light, rgba(0, 210, 255, 0.15));
  border-color: var(--primary, #00d2ff);
  color: var(--primary, #00d2ff);
}

.prov-chip-btn.active {
  font-weight: 700;
}

.chip-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}

.chip-check {
  margin-left: -0.1rem;
}

.dash-active-filters-bar {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--border-subtle);
  font-size: 0.8rem;
  flex-wrap: wrap;
}

.filter-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: rgba(0, 210, 255, 0.08);
  border: 1px solid rgba(0, 210, 255, 0.25);
  color: var(--text-secondary);
  padding: 0.2rem 0.6rem;
  border-radius: 9999px;
  font-size: 0.75rem;
}

.filter-pill strong {
  color: var(--primary);
}

.pill-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.pill-remove-btn {
  background: none;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 1px;
  border-radius: 50%;
  transition: all 0.15s;
}

.pill-remove-btn:hover {
  color: #f43f5e;
  background: rgba(244, 63, 94, 0.2);
}

/* KPI GRID */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
}

.kpi-card {
  display: flex;
  flex-direction: column;
}

.kpi-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.75rem;
}

.kpi-title {
  color: var(--text-secondary);
  font-size: 0.875rem;
  font-weight: 600;
}

.kpi-icon-box {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
}

.icon-primary {
  background: var(--primary-light);
  color: var(--primary);
}

.icon-emerald {
  background: var(--emerald-bg);
  color: #34d399;
}

.icon-amber {
  background: var(--amber-bg);
  color: #fbbf24;
}

.kpi-value {
  font-size: 2rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  margin-bottom: 0.5rem;
}

.kpi-subtext {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.8rem;
}

.charts-grid {
  display: grid;
  grid-template-columns: 2fr 1.2fr;
  gap: 1.5rem;
}

@media (max-width: 1024px) {
  .charts-grid {
    grid-template-columns: 1fr;
  }
}

.chart-card {
  display: flex;
  flex-direction: column;
}

.chart-header {
  margin-bottom: 1.25rem;
}

.chart-header h3 {
  font-size: 1.1rem;
}

.chart-container {
  height: 280px;
  position: relative;
}

.doughnut-container {
  height: 240px;
}

.chart-empty {
  height: 240px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-muted);
  font-size: 0.875rem;
}

.bottom-grid {
  display: grid;
  grid-template-columns: 1fr 1.5fr;
  gap: 1.5rem;
}

@media (max-width: 1024px) {
  .bottom-grid {
    grid-template-columns: 1fr;
  }
}

.section-title-box {
  padding-bottom: 1.25rem;
  margin-bottom: 1.25rem;
  border-bottom: 1px solid var(--border-subtle);
}

.title-with-icon {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.title-with-icon h3 {
  font-size: 1.05rem;
}

.top-products-list {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.product-item {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  background: rgba(255, 255, 255, 0.02);
  padding: 0.75rem 1rem;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
}

.prod-rank {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--bg-surface);
  font-size: 0.75rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--primary);
}

.prod-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.prod-name {
  font-weight: 700;
  font-size: 0.875rem;
}

.prod-ca {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.prod-sales-badge {
  font-size: 0.75rem;
  font-weight: 700;
  color: #34d399;
}

.rank-pill {
  display: inline-flex;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 800;
}

.rank-1 { background: rgba(245, 158, 11, 0.2); color: #fbbf24; border: 1px solid rgba(245, 158, 11, 0.4); }
.rank-2 { background: rgba(148, 163, 184, 0.2); color: #cbd5e1; border: 1px solid rgba(148, 163, 184, 0.4); }
.rank-3 { background: rgba(217, 119, 6, 0.2); color: #f59e0b; border: 1px solid rgba(217, 119, 6, 0.4); }

.points-val {
  font-weight: 800;
  color: var(--amber);
}

.spin-icon {
  animation: spin 1s linear infinite;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* MEDIA BUYER KPI & SECTION STYLING */
.icon-purple {
  background: rgba(168, 85, 247, 0.16);
  color: #c084fc;
}

.text-purple {
  color: #c084fc;
}

.text-cyan {
  color: #38bdf8;
}

.media-buyer-section {
  padding: 1.5rem;
  background: linear-gradient(145deg, rgba(15, 23, 42, 0.85) 0%, rgba(30, 27, 75, 0.35) 100%);
  border: 1px solid rgba(168, 85, 247, 0.25);
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3), 0 0 20px -5px rgba(168, 85, 247, 0.15);
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.mb-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.mb-header-title-wrap {
  display: flex;
  align-items: flex-start;
  gap: 1rem;
}

.mb-icon-badge {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  background: linear-gradient(135deg, rgba(168, 85, 247, 0.3), rgba(99, 102, 241, 0.3));
  border: 1px solid rgba(168, 85, 247, 0.4);
  color: #e879f9;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.mb-title-row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.mb-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: #f8fafc;
}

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

.badge-prov {
  background: rgba(56, 189, 248, 0.12);
  color: #38bdf8;
  border: 1px solid rgba(56, 189, 248, 0.3);
  font-size: 0.72rem;
  padding: 0.15rem 0.5rem;
  border-radius: 9999px;
  font-weight: 600;
}

.btn-config-mb {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  background: rgba(168, 85, 247, 0.15);
  border-color: rgba(168, 85, 247, 0.35);
  color: #e9d5ff;
  font-weight: 600;
  transition: all 0.2s ease;
}

.btn-config-mb:hover {
  background: rgba(168, 85, 247, 0.3);
  border-color: rgba(168, 85, 247, 0.6);
  color: #fff;
}

.mb-content-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
  gap: 1.25rem;
}

.mb-box {
  background: rgba(15, 23, 42, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: var(--radius-md);
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.mb-box-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.mb-box-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: #cbd5e1;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

.mb-progress-block {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.mb-progress-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.85rem;
}

.progress-bar-track {
  width: 100%;
  height: 10px;
  background: rgba(255, 255, 255, 0.08);
  border-radius: 9999px;
  overflow: hidden;
  position: relative;
}

.progress-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #f59e0b 0%, #3b82f6 50%, #10b981 100%);
  border-radius: 9999px;
  transition: width 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

.progress-bar-fill.fill-complete {
  background: linear-gradient(90deg, #10b981, #059669);
  box-shadow: 0 0 10px rgba(16, 185, 129, 0.5);
}

.mb-progress-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.78rem;
  color: var(--text-secondary);
}

.mb-notice {
  font-size: 0.82rem;
  line-height: 1.45;
  padding: 0.85rem 1rem;
  border-radius: var(--radius-sm);
}

.notice-success {
  background: rgba(16, 185, 129, 0.12);
  border: 1px solid rgba(16, 185, 129, 0.3);
  color: #6ee7b7;
}

.notice-warning {
  background: rgba(245, 158, 11, 0.12);
  border: 1px solid rgba(245, 158, 11, 0.3);
  color: #fcd34d;
}

.rules-cards-stack {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.rule-detail-card {
  padding: 0.85rem 1rem;
  border-radius: var(--radius-sm);
  background: rgba(30, 41, 59, 0.5);
  border: 1px solid rgba(255, 255, 255, 0.06);
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.rule-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.rule-tag {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
}

.tag-cyan {
  background: rgba(56, 189, 248, 0.15);
  color: #38bdf8;
  border: 1px solid rgba(56, 189, 248, 0.3);
}

.tag-emerald {
  background: rgba(52, 211, 153, 0.15);
  color: #34d399;
  border: 1px solid rgba(52, 211, 153, 0.3);
}

.rule-pct {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--text-secondary);
}

.rule-card-body {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.85rem;
}

.rule-stat {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.rule-stat .lbl {
  color: var(--text-muted);
  font-size: 0.78rem;
}

.rule-total-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.85rem 1rem;
  border-radius: var(--radius-sm);
  background: rgba(168, 85, 247, 0.12);
  border: 1px solid rgba(168, 85, 247, 0.3);
}

.total-lbl {
  font-size: 0.85rem;
  font-weight: 700;
  color: #e9d5ff;
}

.total-val {
  font-size: 1.15rem;
  font-weight: 800;
}

.text-muted-strikethrough {
  color: var(--text-muted);
  text-decoration: line-through;
}

/* MODAL STYLES */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.75);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 1rem;
}

.modal-card {
  background: #0f172a;
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: var(--radius-lg);
  width: 100%;
  max-width: 540px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
  overflow: hidden;
  animation: modalIn 0.2s ease-out;
}

@keyframes modalIn {
  from { opacity: 0; transform: scale(0.95); }
  to { opacity: 1; transform: scale(1); }
}

.modal-header {
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.btn-close {
  background: transparent;
  border: none;
  color: var(--text-secondary);
  cursor: pointer;
  padding: 0.25rem;
  border-radius: 4px;
}

.btn-close:hover {
  color: #fff;
  background: rgba(255, 255, 255, 0.1);
}

.modal-body {
  padding: 1.5rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.provenances-checkbox-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 0.75rem;
  background: rgba(0, 0, 0, 0.25);
  border-radius: var(--radius-sm);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.prov-checkbox-label {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.85rem;
  color: #e2e8f0;
  cursor: pointer;
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.05);
}

.modal-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.75rem;
  padding-top: 1rem;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}

/* Dashboard Filter & Leaderboard Search/Sort Styles */
.filter-vendor-dash .vendor-input-group {
  display: flex;
  align-items: center;
  gap: 0.4rem;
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
  height: 38px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0 10px;
}

.dash-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.6rem;
  margin-bottom: 0.85rem;
}

.table-tools-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.table-search-box {
  position: relative;
  display: flex;
  align-items: center;
}

.table-search-box .search-ic {
  position: absolute;
  left: 0.6rem;
  pointer-events: none;
}

.table-search-input {
  background: var(--bg-input, rgba(10, 20, 36, 0.8));
  border: 1px solid var(--border-subtle, rgba(255, 255, 255, 0.1));
  border-radius: var(--radius-sm, 8px);
  padding: 0.35rem 1.6rem 0.35rem 1.7rem;
  font-size: 0.78rem;
  color: #fff;
  outline: none;
  min-width: 140px;
  max-width: 180px;
  transition: all 0.2s ease;
}

.table-search-input:focus {
  border-color: var(--primary, #00d2ff);
  box-shadow: 0 0 8px rgba(0, 210, 255, 0.2);
}

.btn-clear-search-sm {
  position: absolute;
  right: 0.4rem;
  background: none;
  border: none;
  color: var(--text-muted);
  font-size: 0.72rem;
  cursor: pointer;
}

.th-sort-wrap {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.th-sort-wrap .sort-icon {
  color: var(--text-muted);
  opacity: 0.6;
  transition: all 0.15s ease;
}

th:hover .th-sort-wrap .sort-icon {
  opacity: 1;
  color: var(--primary, #00d2ff);
}

.top-prod-sort-btns {
  display: flex;
  gap: 3px;
  background: rgba(0, 0, 0, 0.25);
  padding: 2px;
  border-radius: var(--radius-sm, 8px);
  border: 1px solid rgba(255, 255, 255, 0.05);
}

.btn-sort-pill {
  background: none;
  border: none;
  color: var(--text-muted);
  font-size: 0.7rem;
  font-weight: 600;
  padding: 0.25rem 0.55rem;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-sort-pill.active {
  background: rgba(0, 210, 255, 0.15);
  color: var(--primary, #00d2ff);
}

/* ========================================================
   ADMIN FINANCE & EXPENSES DASHBOARD STYLES
   ======================================================== */
.kpi-card-expense {
  border-color: rgba(244, 63, 94, 0.35);
  box-shadow: 0 8px 24px rgba(244, 63, 94, 0.08);
}

.kpi-card-net-admin {
  background: linear-gradient(145deg, rgba(16, 185, 129, 0.08) 0%, rgba(6, 13, 25, 0.9) 100%);
  border: 1.5px solid rgba(16, 185, 129, 0.4);
  box-shadow: 0 10px 30px rgba(16, 185, 129, 0.15);
  position: relative;
  overflow: hidden;
}

.kpi-card-net-admin::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg, #10b981, #00d2ff, #8b5cf6);
}

.icon-rose {
  background: rgba(244, 63, 94, 0.14);
  color: #f43f5e;
}

.icon-luxury {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.2) 0%, rgba(0, 210, 255, 0.2) 100%);
  color: #34d399;
  border: 1px solid rgba(16, 185, 129, 0.4);
}

.text-luxury {
  background: linear-gradient(135deg, #34d399 0%, #00d2ff 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  font-weight: 800;
}

.badge-luxury {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.18) 0%, rgba(0, 210, 255, 0.18) 100%);
  color: #38bdf8;
  border: 1px solid rgba(0, 210, 255, 0.35);
  font-weight: 700;
}

.hover-badge {
  text-decoration: none;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.hover-badge:hover {
  background: rgba(244, 63, 94, 0.28);
  transform: translateY(-1px);
}

/* Admin Finance Section */
.admin-finance-section {
  border: 1.5px solid rgba(0, 210, 255, 0.25);
  background: linear-gradient(145deg, rgba(14, 27, 48, 0.85) 0%, rgba(8, 17, 31, 0.95) 100%);
  box-shadow: 0 12px 36px rgba(0, 0, 0, 0.4);
  margin-top: 1.5rem;
  padding: 1.5rem 1.75rem;
}

.af-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid var(--border-subtle);
}

.af-header-title-wrap {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.af-icon-badge {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.2) 0%, rgba(0, 210, 255, 0.2) 100%);
  border: 1.5px solid rgba(0, 210, 255, 0.4);
  color: #00d2ff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.af-title-row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.af-title {
  font-size: 1.15rem;
  font-weight: 800;
  margin: 0;
}

/* Waterfall Formula Grid */
.af-waterfall-grid {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.af-card {
  flex: 1;
  min-width: 190px;
  background: rgba(10, 20, 36, 0.65);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1.1rem 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  transition: transform var(--transition-fast), border-color var(--transition-fast);
}

.af-card:hover {
  transform: translateY(-2px);
}

.af-card.step-marge {
  border-color: rgba(16, 185, 129, 0.3);
}

.af-card.step-expense {
  border-color: rgba(244, 63, 94, 0.3);
}

.af-card.step-mb {
  border-color: rgba(168, 85, 247, 0.3);
}

.af-card.step-net {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.12) 0%, rgba(0, 210, 255, 0.08) 100%);
  border: 1.5px solid rgba(16, 185, 129, 0.45);
  box-shadow: 0 8px 24px rgba(16, 185, 129, 0.15);
}

.af-step-label {
  font-size: 0.65rem;
  font-weight: 800;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}

.af-step-val {
  font-size: 1.35rem;
  font-weight: 800;
  font-family: var(--font-mono);
  line-height: 1.2;
}

.af-step-sub {
  font-size: 0.725rem;
  line-height: 1.3;
}

.af-operator {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.4);
  border: 1px solid var(--border-subtle);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

/* Category Breakdown in Admin Finance */
.af-cat-breakdown {
  margin-top: 1.25rem;
  padding-top: 1rem;
  border-top: 1px dashed var(--border-subtle);
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.af-cat-header {
  font-size: 0.725rem;
}

.af-cat-list {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.af-cat-item {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  background: rgba(0, 0, 0, 0.3);
  padding: 0.35rem 0.75rem;
  border-radius: 9999px;
  border: 1px solid rgba(244, 63, 94, 0.2);
  font-size: 0.775rem;
}

.af-cat-name {
  font-weight: 600;
  color: var(--text-main);
}

.af-cat-amount {
  font-weight: 700;
}

@media (max-width: 900px) {
  .af-waterfall-grid {
    flex-direction: column;
    align-items: stretch;
  }
  .af-operator {
    align-self: center;
    margin: -0.25rem 0;
  }
}

/* COMMUNITY MANAGER DASHBOARD & SALES SECTION STYLES */
.cm-banner-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem 1.75rem;
  background: linear-gradient(135deg, rgba(79, 70, 229, 0.25) 0%, rgba(129, 140, 248, 0.1) 100%);
  border: 1.5px solid rgba(129, 140, 248, 0.35);
  border-radius: var(--radius-lg);
  box-shadow: 0 10px 30px rgba(79, 70, 229, 0.15);
  margin-bottom: 1.5rem;
  gap: 1.5rem;
  flex-wrap: wrap;
}

.cm-banner-left {
  display: flex;
  align-items: center;
  gap: 1.25rem;
}

.cm-badge-icon {
  width: 54px;
  height: 54px;
  border-radius: var(--radius-md);
  background: linear-gradient(135deg, #6366f1, #818cf8);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 20px rgba(99, 102, 241, 0.35);
  flex-shrink: 0;
}

.cm-role-pill {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #c7d2fe;
  background: rgba(99, 102, 241, 0.25);
  border: 1px solid rgba(129, 140, 248, 0.35);
  padding: 0.2rem 0.65rem;
  border-radius: 9999px;
  margin-bottom: 0.35rem;
}

.cm-banner-title {
  font-size: 1.35rem;
  font-weight: 800;
  color: #fff;
  margin: 0 0 0.25rem 0;
}

.cm-banner-desc {
  font-size: 0.85rem;
  color: var(--text-secondary);
  margin: 0;
  max-width: 600px;
}

.cm-hero-stat {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  background: rgba(15, 23, 42, 0.6);
  padding: 1rem 1.5rem;
  border-radius: var(--radius-md);
  border: 1px solid rgba(129, 140, 248, 0.25);
}

.cm-hero-label {
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
  color: #a5b4fc;
}

.cm-hero-val {
  font-size: 1.75rem;
  font-weight: 800;
  font-family: var(--font-mono);
}

.cm-hero-sub {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.icon-cm {
  background: rgba(99, 102, 241, 0.16);
  color: #818cf8;
}

.text-indigo {
  color: #818cf8;
}

.badge-indigo {
  background: rgba(99, 102, 241, 0.18);
  color: #c7d2fe;
  border: 1px solid rgba(129, 140, 248, 0.35);
}

.badge-purple {
  background: rgba(168, 85, 247, 0.18);
  color: #e9d5ff;
  border: 1px solid rgba(168, 85, 247, 0.35);
}

.btn-config-shortcut {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.15);
  color: #e2e8f0;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-config-shortcut:hover {
  background: rgba(99, 102, 241, 0.25);
  border-color: rgba(129, 140, 248, 0.4);
  color: #fff;
}

.af-card.step-cm {
  border-color: rgba(99, 102, 241, 0.35);
}

.cm-sales-section {
  margin-top: 1.5rem;
  padding: 1.5rem 1.75rem;
  border: 1px solid rgba(129, 140, 248, 0.25);
  background: linear-gradient(145deg, rgba(15, 23, 42, 0.85) 0%, rgba(30, 27, 75, 0.35) 100%);
  border-radius: var(--radius-lg);
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.cm-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 1rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.cm-header-title-wrap {
  display: flex;
  align-items: flex-start;
  gap: 1rem;
}

.cm-title-row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.cm-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: #f8fafc;
  margin: 0;
}

.cm-table th {
  font-size: 0.75rem;
  text-transform: uppercase;
  color: var(--text-secondary);
}

.cm-table td {
  padding: 0.75rem 1rem;
  vertical-align: middle;
}

.cm-applied-rules-strip {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.75rem;
}

.cm-applied-rule-chip {
  background: rgba(15, 23, 42, 0.55);
  border: 1px solid rgba(129, 140, 248, 0.25);
  border-radius: var(--radius-md);
  padding: 0.75rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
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
  font-size: 0.85rem;
  color: #f8fafc;
}

.modal-card-cm {
  max-width: 740px;
  width: 95%;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
}

.cm-modal-body {
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.cm-rules-history-section {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.cm-rules-history-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.btn-xs {
  padding: 0.3rem 0.65rem;
  font-size: 0.75rem;
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
}

.cm-rules-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  max-height: 210px;
  overflow-y: auto;
  padding-right: 0.25rem;
}

.cm-rule-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.65rem 0.85rem;
  border-radius: var(--radius-md);
  background: rgba(15, 23, 42, 0.5);
  border: 1px solid rgba(255, 255, 255, 0.08);
  transition: all var(--transition-fast);
}

.cm-rule-item:hover {
  border-color: rgba(129, 140, 248, 0.4);
  background: rgba(99, 102, 241, 0.08);
}

.cm-rule-item.is-selected {
  border-color: #818cf8;
  background: rgba(99, 102, 241, 0.16);
}

.cm-rule-item.is-inactive {
  opacity: 0.65;
}

.cm-rule-item-main {
  flex: 1;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  min-width: 0;
}

.cm-rule-item-top {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.cm-rule-name {
  font-weight: 700;
  font-size: 0.85rem;
  color: #f8fafc;
}

.cm-rule-item-meta {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.cm-rule-item-actions {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-shrink: 0;
}

.btn-icon-sm {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.05);
  color: #cbd5e1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-icon-sm:hover {
  background: rgba(99, 102, 241, 0.25);
  border-color: rgba(129, 140, 248, 0.45);
  color: #fff;
}

.btn-icon-sm.btn-icon-danger:hover {
  background: rgba(239, 68, 68, 0.25);
  border-color: rgba(239, 68, 68, 0.45);
  color: #fca5a5;
}

.cm-modal-divider {
  border: none;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  margin: 0.25rem 0;
}

.cm-form-mode-banner {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  margin-bottom: 0.75rem;
  padding: 0.6rem 0.85rem;
  border-radius: var(--radius-md);
  background: rgba(99, 102, 241, 0.1);
  border: 1px solid rgba(129, 140, 248, 0.25);
}

.btn-link-xs {
  background: none;
  border: none;
  color: #818cf8;
  font-size: 0.72rem;
  cursor: pointer;
  padding: 0;
  text-decoration: underline;
}

.btn-link-xs:hover {
  color: #a5b4fc;
}

.cm-active-toggle-group {
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.cm-active-checkbox {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.82rem;
  color: #e2e8f0;
  cursor: pointer;
  padding-top: 0.35rem;
}

.badge-muted {
  background: rgba(148, 163, 184, 0.16);
  color: #cbd5e1;
  border: 1px solid rgba(148, 163, 184, 0.3);
}

.alert-success {
  background: rgba(16, 185, 129, 0.15);
  border: 1px solid rgba(16, 185, 129, 0.35);
  color: #6ee7b7;
  padding: 0.65rem 0.9rem;
  border-radius: var(--radius-md);
  font-size: 0.82rem;
}
</style>
