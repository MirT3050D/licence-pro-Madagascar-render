<template>
  <aside class="sidebar">
    <!-- Brand Header -->
    <div class="sidebar-header">
      <div class="brand-logo">
        <div class="logo-img-box">
          <img src="/logo.png" alt="Licence Pro Madagascar" class="sidebar-logo-img" />
        </div>
        <div class="logo-text">
          <span class="brand-title">Licence Pro</span>
          <span class="brand-subtitle">Madagascar</span>
        </div>
      </div>
    </div>

    <!-- Navigation Menu -->
    <nav class="sidebar-nav">
      <div class="nav-section-title">ACTIVITÉ</div>

      <router-link to="/" class="nav-item" :class="{ active: $route.path === '/' }">
        <LayoutDashboard :size="17" />
        <span>Tableau de bord</span>
      </router-link>

      <router-link to="/ventes" class="nav-item" :class="{ active: $route.path.startsWith('/ventes') }">
        <ShoppingCart :size="17" />
        <span>Ventes</span>
      </router-link>

      <router-link to="/produits" class="nav-item" :class="{ active: $route.path.startsWith('/produits') }">
        <Package :size="17" />
        <span>Produits & Licences</span>
      </router-link>

      <router-link to="/clients" class="nav-item" :class="{ active: $route.path.startsWith('/clients') }">
        <Users :size="17" />
        <span>Clients</span>
      </router-link>

      <div class="nav-section-title">CONFIGURATION</div>

      <router-link to="/provenances" class="nav-item" :class="{ active: $route.path.startsWith('/provenances') }">
        <Share2 :size="17" />
        <span>Canaux de provenance</span>
      </router-link>

      <router-link to="/fournisseurs" class="nav-item" :class="{ active: $route.path.startsWith('/fournisseurs') }">
        <Truck :size="17" />
        <span>Fournisseurs</span>
      </router-link>

      <router-link to="/paiements" class="nav-item" :class="{ active: $route.path.startsWith('/paiements') }">
        <CreditCard :size="17" />
        <span>Modes de règlement</span>
      </router-link>

      <template v-if="!SOLO_MODE && isSuperAdmin">
        <div class="nav-section-title">ADMINISTRATION</div>

        <router-link to="/utilisateurs" class="nav-item" :class="{ active: $route.path.startsWith('/utilisateurs') }">
          <UserCheck :size="17" />
          <span>Équipe & Utilisateurs</span>
        </router-link>
      </template>

      <div class="nav-section-title">COMPTE</div>

      <router-link to="/profil" class="nav-item" :class="{ active: $route.path.startsWith('/profil') }">
        <User :size="17" />
        <span>Mon Profil</span>
      </router-link>
    </nav>

    <!-- User Profile & Logout in Bottom Footer -->
    <div class="sidebar-footer">
      <div class="user-brief">
        <div class="user-avatar">
          {{ userInitials }}
        </div>
        <div class="user-details">
          <div class="user-name">{{ user?.prenom }} {{ user?.nom }}</div>
          <div v-if="SOLO_MODE" class="user-role">Admin · Solo</div>
          <div v-else class="user-role">{{ user?.role?.label || 'Utilisateur' }} ({{ user?.role?.point || 0 }} pts)</div>
        </div>
      </div>

      <button @click="handleLogout" class="btn-logout" title="Déconnexion" aria-label="Déconnexion">
        <LogOut :size="16" />
      </button>
    </div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import {
  LayoutDashboard,
  ShoppingCart,
  Package,
  Users,
  CreditCard,
  User,
  LogOut,
  Share2,
  Truck,
  UserCheck,
} from '@lucide/vue'
import { useAuth } from '../composables/useAuth'
import { SOLO_MODE } from '../config'

const router = useRouter()
const { user, logout, isSuperAdmin } = useAuth()

const userInitials = computed(() => {
  if (!user.value) return 'LP'
  const p = user.value.prenom ? user.value.prenom[0].toUpperCase() : ''
  const n = user.value.nom ? user.value.nom[0].toUpperCase() : ''
  return p + n || 'LP'
})

function handleLogout() {
  logout()
  router.push('/login')
}
</script>

<style scoped>
.sidebar {
  width: var(--sidebar-width);
  flex-shrink: 0;
  background: var(--sidebar-bg);
  border-right: 1px solid var(--sidebar-border);
  display: flex;
  flex-direction: column;
  height: 100vh;
  position: sticky;
  top: 0;
  z-index: 40;
  user-select: none;
}

.sidebar-header {
  height: var(--navbar-height);
  padding: 0 1rem;
  border-bottom: 1px solid var(--sidebar-border);
  display: flex;
  align-items: center;
}

.brand-logo {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.logo-img-box {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #07152B;
  border: 1.5px solid rgba(0, 210, 255, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  flex-shrink: 0;
}

.sidebar-logo-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.logo-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}

.brand-title {
  font-weight: 700;
  font-size: 0.9rem;
  letter-spacing: -0.02em;
  color: var(--sidebar-text);
}

.brand-subtitle {
  font-size: 0.65rem;
  font-weight: 600;
  color: var(--sidebar-brand-sub);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.sidebar-nav {
  flex: 1;
  padding: 0.75rem 0.65rem;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  overflow-y: auto;
}

.nav-section-title {
  font-size: 0.64rem;
  font-weight: 700;
  color: var(--sidebar-text-muted);
  letter-spacing: 0.08em;
  padding: 0.85rem 0.65rem 0.3rem;
}

.nav-section-title:first-child {
  padding-top: 0.25rem;
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding: 0.5rem 0.7rem;
  border-radius: var(--radius-sm);
  color: var(--sidebar-text-secondary);
  font-size: 0.835rem;
  font-weight: 500;
  text-decoration: none;
  transition: background-color var(--transition-fast), color var(--transition-fast);
}

.nav-item:hover {
  color: var(--sidebar-text);
  background: var(--sidebar-hover-bg);
}

.nav-item.active {
  color: var(--sidebar-active-text);
  background: var(--sidebar-active-bg);
  font-weight: 600;
}

.nav-item.active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--brand-indicator-v);
}

.nav-item.active svg {
  color: var(--sidebar-active-text);
}

.sidebar-footer {
  padding: 0.75rem 0.85rem;
  border-top: 1px solid var(--sidebar-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  background: var(--sidebar-footer-bg);
}

.user-brief {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-width: 0;
  overflow: hidden;
}

.user-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--sidebar-active-bg);
  border: 1px solid rgba(0, 210, 255, 0.35);
  color: var(--sidebar-active-text);
  font-weight: 700;
  font-size: 0.75rem;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.user-details {
  min-width: 0;
  overflow: hidden;
}

.user-name {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--sidebar-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-role {
  font-size: 0.7rem;
  color: var(--sidebar-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.btn-logout {
  background: none;
  border: 1px solid transparent;
  color: var(--sidebar-text-muted);
  cursor: pointer;
  width: 28px;
  height: 28px;
  border-radius: var(--radius-xs);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  transition: color var(--transition-fast), background-color var(--transition-fast);
}

.btn-logout:hover {
  color: var(--rose-text);
  background: var(--rose-soft);
}
</style>
