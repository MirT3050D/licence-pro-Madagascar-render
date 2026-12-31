# Licence Pro Madagascar — 2027 Solo Upgrade Specification (`UPGRADE_TODO.md`)

> **Format:** Every task below follows the 4-part implementation template:
> 1. **Description** — exact problem/goal and why it matters
> 2. **Frontend** — exact files, lines, and changes (`None` if not applicable)
> 3. **Backend** — exact files, lines, and changes (`None` if not applicable)
> 4. **Database** — exact SQL table(s) involved (`None` if not applicable)
>
> **Database Tables Reference (from Django models):**
> `role` · `utilisateur` · `produit` · `prix` · `activation` · `provenance` · `client` · `methode_paiement` · `fournisseur` · `vente` · `commande` · `media_buyer_commission` · `community_manager_commission` · *(deleted in migration 0008: `depense`)*

---

## PHASE 0 — P0 Live Chrome Blocker (Must Fix Before Live Visual Audit)

### [x] Task 0.1 — Fix Infinite Hard-Reload Loop on `/login` (Fresh/Unauthenticated Browser)
1. **Description**
   Discovered live in Chrome (`http://localhost:5173/login`): opening the app without a saved JWT token causes an unusable infinite full-page reload loop (~3–5 reloads/sec, blank white flashing screen, hundreds of `401 Unauthorized` errors on `GET /api/sync/`). Because `App.vue` mounts `<TopNavbar />` before `vue-router` resolves `/login`, `TopNavbar.onMounted()` calls `GET /api/sync/`, which returns `401`, and `client.js` calls `window.location.href = '/login'` unconditionally even when already on `/login`. *(After reinstalling Windows, you would hit this exact blocker on first launch!)*
2. **Frontend**
   - `frontend/src/App.vue` (lines 3–23): Only render the authenticated shell (`<Sidebar />`, `<TopNavbar />`) when `isAuthenticated` is true AND `$route.name && $route.name !== 'login'`.
   - `frontend/src/components/TopNavbar.vue` (lines 98–135): Guard `checkRemoteStatus()` inside `onMounted` with `if (!isAuthenticated.value) return`.
   - `frontend/src/api/client.js` (lines 23–34): In `redirectToLogin()`, skip `window.location.href = '/login'` if `window.location.pathname === '/login'` (and skip hash assignment on `file:` if `window.location.hash === '#/login'`).
3. **Backend**
   - None.
4. **Database**
   - None.

---

## PHASE 1 — Infrastructure, Port `18765`, SQLite Migration & AI Removal

### [x] Task 1.1 — Move Local Django Port from `8000` to `18765` & Remove Hardcoded Personal Path
1. **Description**
   Port `8000` conflicts with school/study web servers. Standardize the local backend port on `18765` everywhere, and remove the hardcoded `C:\Users\rahaj\...` path so the Electron app stays portable after reinstalling Windows.
2. **Frontend**
   - `frontend/electron/main.cjs` (lines 12, 16, 49, 69, 95, 98, 125): Define `const BACKEND_PORT = 18765` at top of file, replace every `8000` with `BACKEND_PORT`, and remove hardcoded `'C:\\Users\\rahaj\\perso\\Licence pro Madagascar\\App\\backend'` on line 49 (keep relative paths + optional `process.env.BACKEND_DIR`).
   - `frontend/.env` (line 2): Change `VITE_API_URL=http://127.0.0.1:8000/api` → `VITE_API_URL=http://127.0.0.1:18765/api`.
   - `frontend/.env.development` (line 2): Change `VITE_API_URL=http://127.0.0.1:8000/api` → `VITE_API_URL=http://127.0.0.1:18765/api`.
   - `frontend/vite.config.js` (lines 18, 22): Change proxy targets `/api` and `/media` from `http://127.0.0.1:8000` → `http://127.0.0.1:18765`.
3. **Backend**
   - None (Django listens on the port passed to `manage.py runserver 127.0.0.1:18765`).
4. **Database**
   - None.

---

### [x] Task 1.2 — Switch Local Database to SQLite (No Docker) & Import `backup_2026.json`
1. **Description**
   Eliminate the need for Docker or a running PostgreSQL service on the laptop. Use a single local SQLite file (`backend/db.sqlite3`) synced via `C:\Users\rahaj\perso` on Google Drive, import all 2026 PostgreSQL data from `backend/backup_2026.json`, prevent SQLite write-lock crashes from background Google Sheets sync threads, and protect `backup_2026.json` from being pushed to GitHub.
2. **Frontend**
   - `frontend/src/components/TopNavbar.vue` (lines 9-29, 98-131): Hide or re-purpose the Neon cloud `Synchroniser` button when no `REMOTE_DATABASE_URL` is configured (or replace with a **1-click SQLite Backup** action).
3. **Backend**
   - `.gitignore`: Add `backend/backup_2026.json` so client records are never committed to GitHub.
   - `backend/config/settings.py` (lines 98-115):
     - Change default `DATABASE_URL` from `postgresql://postgres:admin123@localhost:5432/licence_pro_mada` to `f"sqlite:///{BASE_DIR / 'db.sqlite3'}"`.
     - When `DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3'`, set `CONN_MAX_AGE = 0` and `'OPTIONS': {'timeout': 20}` to avoid `OperationalError: database is locked`.
   - `backend/.env`: Set `DATABASE_URL=sqlite:///db.sqlite3`.
   - `backend/requirements.txt`: Add `tzdata` (required for `TIME_ZONE = 'Indian/Antananarivo'` `date__date` lookups on Windows SQLite).
   - `backend/sales/signals.py`: Call `django.db.close_old_connections()` inside the `threading.Timer` worker before/after reading DB for Google Sheets sync so SQLite connections are never held across threads.
   - Migration/Import commands to run once:
     - `.\backend\.venv\Scripts\python.exe -X utf8 backend\manage.py migrate`
     - `.\backend\.venv\Scripts\python.exe -X utf8 backend\manage.py loaddata backend\backup_2026.json`
     - Verify row counts across every table match `backup_2026.json`.
4. **Database**
   - All tables migrated & populated in `backend/db.sqlite3`: `role`, `utilisateur`, `produit`, `prix`, `activation`, `provenance`, `client`, `methode_paiement`, `fournisseur`, `vente`, `commande`, `media_buyer_commission`, `community_manager_commission`.

---

### [x] Task 1.3 — Remove the AI Assistant Completely
1. **Description**
   Remove the unused AI Assistant drawer, endpoints, Vertex AI/Gemini dependencies, and its unauthenticated `/api/ai/status/` security leak (`AllowAny` exposing GCP metadata & burning API quota). Preserve `requests` explicitly so Google Sheets sync keeps working. *Live Chrome audit confirmed:* the floating `Assistant IA` pill overlaps KPIs/row actions on all 8 pages, and its closed off-canvas drawer (`translateX(100%)`) leaks past the document width causing horizontal scroll overflow — removing it eliminates both visual bugs immediately.
2. **Frontend**
   - Delete `frontend/src/components/AIAssistantDrawer.vue`.
   - `frontend/src/App.vue` (lines 22, 29): Remove `<AIAssistantDrawer />` and its import.
   - `frontend/src/views/SalesView.vue` (lines 1537-1545): Remove `sessionStorage.getItem('prefill_sale')` AI handoff code.
   - `frontend/index.html` (line 7): Remove `"et assistant IA"` from `<meta name="description">`.
3. **Backend**
   - Delete `backend/ai_assistant/` directory entirely.
   - `backend/config/settings.py` (line 58): Remove `'ai_assistant'` from `INSTALLED_APPS`.
   - `backend/config/urls.py` (lines 21, 51): Remove `"ai": "/api/ai/"` from `home_view` and `path('api/ai/', include('ai_assistant.urls'))`.
   - `backend/requirements.txt` (line 10): Remove `google-cloud-aiplatform>=2.0.0` and explicitly add `requests` (used by `backend/sales/google_sheets.py:156,246`).
   - `backend/.env.example` (lines 12-14): Remove `GEMINI_API_KEY` and `OPENAI_API_KEY` comments.
   - *(Keep `backend/catalog/management/commands/seed_catalog.py` untouched — it only mentions "Gemini Advanced" as a product name.)*
4. **Database**
   - None (`ai_assistant` defines no database tables).

---

## PHASE 2 — Critical Backend Bugs & Security Fixes

### [x] Task 2.1 — Fix Plaintext Password Bug & Privilege Escalation on User CRUD
1. **Description**
   `create()` and `update()` (which hash passwords via `set_password()`) were accidentally indented inside `UtilisateurSimpleSerializer` instead of `UtilisateurSerializer`. Creating/updating users through the admin serializer currently saves passwords in **plaintext**. Additionally, `is_staff`/`is_superuser` are writable by non-superusers and login reveals whether an email exists.
2. **Frontend**
   - None.
3. **Backend**
   - `backend/accounts/serializers.py`:
     - Lines 12-66: Move `create()` and `update()` from `UtilisateurSimpleSerializer` into `UtilisateurSerializer`.
     - Lines 25-29: Mark `is_staff` and `is_superuser` read-only unless `request.user.is_superuser`.
     - Lines 74-86 (`CustomTokenObtainPairSerializer.validate`): Return a single generic `"Email ou mot de passe incorrect."` error for unknown email / wrong password (prevent user enumeration).
     - Lines 118-127 (`RegisterSerializer`): Guard first-user superuser bootstrap cleanly.
   - `backend/accounts/views.py` (lines 82-109): Restrict `UtilisateurViewSet` `list`/`retrieve` to admin users (or return only current user for non-admins) so emails/phones/`is_superuser` aren't leaked.
4. **Database**
   - `utilisateur`, `role`.

---

### [x] Task 2.2 — Fix `FieldError` Crash When Filtering or Sorting Sales by `total`
1. **Description**
   `Vente.total` is a Python `@property`, not a database column. Filtering by `montant_min` / `montant_max` or sorting by `ordering=total` / `-total` crashes with a 500 `django.core.exceptions.FieldError`.
2. **Frontend**
   - None (existing filters in `SalesView.vue` and `DashboardView.vue` already send `montant_min`, `montant_max`, `ordering=total`).
3. **Backend**
   - `backend/sales/views.py`:
     - Lines 285-355 (`VenteViewSet.get_queryset`): Annotate queryset with `total_calc=Coalesce(Sum(F('commandes__quantite') * F('commandes__prix_unitaire'), output_field=DecimalField(max_digits=14, decimal_places=2)), Value(Decimal('0.00')))`. Replace `total__gte` / `total__lte` with `total_calc__gte` / `total_calc__lte`, and map `'total'`/`'-total'` ordering to `'total_calc'`/`'-total_calc'`.
     - Lines 487-492 (`DashboardView.get`): Annotate `ventes_qs` with `total_calc` and filter `ventes_qs` + `commandes_qs` via `vente_id__in=ventes_qs.values('id')` instead of `vente__total__gte`.
4. **Database**
   - `vente`, `commande` (read-only ORM annotation, no schema migration needed).

---

### [x] Task 2.3 — Fix Catalog, Sales & Google Sheets Logic Bugs
1. **Description**
   Fix 6 verified backend logic bugs that cause 500 errors, float precision corruption, or mismatched dashboard/sheet numbers.
2. **Frontend**
   - None.
3. **Backend**
   - `backend/sales/serializers.py`:
     - Lines 163, 211, 260: Validate every `produit_id` exists in `validate_articles()` so missing IDs return `400` instead of `500 DoesNotExist`.
     - Lines 255-258: Preserve `prix_achat` per line item (list/queue per `produit_id` instead of single-key dict overwrite) when updating a sale with multiple lines of the same product.
     - Lines 222-224: Only allow admin users to reassign `user_affilie_id` on sale update.
   - `backend/catalog/serializers.py` (lines 40-42, 64-66): Always `validated_data.pop('prix_initial', None)` so sending both `prix_vente` and `prix_initial` never throws `TypeError`.
   - `backend/catalog/serializers.py` (lines 91-94) & `backend/catalog/views.py` (line 63): Replace `Activation.objects.update_or_create(produit=...)` with safe `.filter(produit=...).order_by('id').first()` update-or-create (avoids `MultipleObjectsReturned` since `Activation.produit` is a `ForeignKey`).
   - `backend/catalog/views.py` (lines 32-34, `changer_prix`): Parse with `Decimal`, reject `NaN`/`Infinity`, and validate `> 0`.
   - `backend/sales/views.py` (lines 523-529, `classement_vendeurs`): Filter `vnt.commandes` by `produit_ids` so leaderboard totals match `kpis.chiffre_affaires`.
   - `backend/sales/google_sheets.py` (lines 29, 55, 231): Filter commandes by `vente__date__year/month` (consistent with `DashboardView`), align empty `eligible_prov_ids` with `sales/cm_utils.py:130`, and include `'commission_cm'` in `sync_all_months()`.
   - `backend/accounts/management/commands/seed_data.py` (lines 151-172): Pass `prix_achat=produit.prix_achat` when creating seeded `Commande` rows.
4. **Database**
   - `vente`, `commande`, `produit`, `prix`, `activation`, `provenance`, `media_buyer_commission`, `community_manager_commission`.

---

### [x] Task 2.4 — Backend & Electron Security Hardening
1. **Description**
   Lock down unsafe defaults (`DEBUG=True`, open CORS + credentials, unrestricted file uploads, unguarded admin write endpoints) and harden Electron's `BrowserWindow`.
2. **Frontend**
   - `frontend/electron/main.cjs` (lines 182-194):
     - Add `sandbox: true` to `webPreferences`.
     - Add `mainWindow.webContents.setWindowOpenHandler` and `will-navigate` so external links open via `shell.openExternal()` (validated `https://`/`http://`) instead of inside Electron.
     - Restrict `F12` / `Ctrl+Shift+I` DevTools shortcut to `if (isDev)` only.
   - `frontend/src/views/SalesView.vue` (line 859): Add `rel="noopener noreferrer"` to supplier website link.
   - `frontend/src/views/ProductsView.vue` (line 72): Validate `lien_achat` starts with `http://` or `https://` before binding `:href`.
   - `frontend/src/router/index.js` (lines 56-60): Add `meta: { requiresAdmin: true }` to `/utilisateurs`.
3. **Backend**
   - `backend/config/settings.py`:
     - Line 20: Default `DEBUG` to `'False'` (explicitly keep `DEBUG=True` in local `.env` during dev if needed).
     - Lines 190-191: Replace `CORS_ALLOW_ALL_ORIGINS = True` with explicit `CORS_ALLOWED_ORIGINS` (including `http://localhost:5173`, `http://127.0.0.1:5173`, and `CORS_ALLOWED_ORIGIN_REGEXES` for Electron `file://` / `null` origin).
   - `backend/sales/views.py`:
     - Lines 830-887 (`SyncDatabaseView`) & 890-935 (`GoogleSheetSyncView`): Require admin permission (`IsAdminRole`).
     - Lines 23-62 (`MethodePaiementViewSet`) & 64-109 (`FournisseurViewSet`): Require admin permission for `create`/`update`/`partial_update`/`destroy`/`toggle_active`.
     - Lines 766-782 (`DashboardView`): Mask `marge_nette`, `commission_media_buyer`, `commission_cm` for non-admins.
   - `backend/catalog/views.py`:
     - Lines 10-106 (`ProduitViewSet`, `PrixViewSet`, `ActivationViewSet`): Require admin permission for write actions.
     - Lines 76-90 (`upload_image`): Enforce allowed extensions (`.png`, `.jpg`, `.jpeg`, `.webp`), verify valid image payload, max size `5 MB`, and validate `image_url` starts with `http://`/`https://`.
4. **Database**
   - `produit`, `prix`, `activation`, `methode_paiement`, `fournisseur`, `vente`, `commande`, `utilisateur`.

---

## PHASE 3 — Frontend Bugs, Expenses Decision & Code Hygiene

### [x] Task 3.1 — Fix the Root Cause of "Scrolling Down to Reach New Client / New Sale Forms"
1. **Description**
   **Root cause verified in code & confirmed live in Chrome (1440×900)!** `<main class="page-content animate-fade">` (`App.vue:15`) uses `animation: fadeIn ... forwards` (`style.css:281-289`), which leaves `transform: translateY(0)` permanently applied on `<main>`. In CSS, ANY ancestor with `transform` traps `position: fixed` elements inside the document height of `<main>` instead of the browser viewport — clicking `+ Nouveau Client` on `/clients` and `+ Nouveau Produit` on `/produits` blurs `<main>` and renders the modal **completely off-screen ~1,500–1,800px down the page**!
   In addition, live inspection of `SalesView.vue` showed a **5-row ~430px filter stack** leaving only 1.5 table rows above the fold, and inside the `Nouvelle Vente` modal even 1 product line pushes `Montant Total à Payer` + `Annuler` + `Valider la vente` below the fold, labels collide (`+ Nouveau🏷N° Commande global`), and auto-preselecting the first client (`Ced Guevara`) and first product creates an accidental-save hazard.
2. **Frontend**
   - `frontend/src/style.css` (lines 281-289): Remove `transform` from `fadeIn` `to` state (or use opacity-only fade on `<main>`) so `<main>` never creates a `position: fixed` containing block.
   - Wrap **ALL** modals in `<Teleport to="body">` across:
     - `frontend/src/views/ClientsView.vue` (lines 264, 349)
     - `frontend/src/views/ProductsView.vue` (lines 119, 223, 393, 417)
     - `frontend/src/views/ProvenancesView.vue` (lines 167, 227)
     - `frontend/src/views/SuppliersView.vue`
     - `frontend/src/views/PaymentMethodsView.vue`
     - `frontend/src/views/UsersView.vue` (lines 234, 316, 376, 424)
     - `frontend/src/views/DashboardView.vue`
   - Add `@click.self` backdrop close + global `Escape` key handler + sticky header/footer (`max-height: 90vh`, internal scrollable `.modal-body`) on every modal.
   - `frontend/src/views/SalesView.vue`:
     - Move a clean **Page Action Header** (`Gestion des Ventes` + prominent `+ Nouvelle Vente` button + collapsible `Filtres avancés` toggle) to the very top of the page above all filters.
     - Remove duplicate `+ Nouvelle Vente` button from filter row 3 (keep a single clean top header CTA or TopNavbar CTA).
     - Remove duplicated Provenance filter (keep either quick chips or dropdown, not both) and fix truncated `"Tous les fournis"` placeholder.
     - Inside the New/Edit Sale modal (lines 515-760): sticky header + sticky footer (`Total + Annuler + Valider la vente` always visible), fix horizontal gap between `Fournisseur global` & `N° Commande global` labels and truck icon spacing, collapse optional per-line supplier/order fields behind a `+ Fournisseur / N° Cmd` toggle (auto-expanded only when filled) to cut modal height by ~50%, and **stop auto-preselecting the first client/product** (show clean empty placeholders instead).
   - `frontend/src/views/ClientsView.vue`:
     - Place a clean top action header (`+ Nouveau Client` button always visible at top-right before filters).
3. **Backend**
   - None.
4. **Database**
   - None (UI-only: interacts with existing `client`, `provenance`, `vente`, `commande`, `produit`, `fournisseur`, `methode_paiement` APIs).

---

### [x] Task 3.2 — Delete Orphaned `ExpensesView.vue` (Confirmed Decision)
1. **Description**
   Confirmed strategic decision: the only non-product business cost is ads, which will be tracked in your personal wallet manager instead of this app. Remove the orphaned 1,692-line `ExpensesView.vue` and unused `Receipt` icon import to keep the desktop app lean and focused on sales, margins, catalog, clients, and suppliers.
2. **Frontend**
   - Delete `frontend/src/views/ExpensesView.vue`.
   - `frontend/src/components/Sidebar.vue` (line 101): Remove unused `Receipt` icon import.
3. **Backend**
   - None (`Depense` was already deleted in `backend/sales/migrations/0008_communitymanagercommission_delete_depense.py`).
4. **Database**
   - None.

---

### [x] Task 3.3 — Frontend Bugs, Duplicate Packages & Resilience Fixes
1. **Description**
   Clean up broken CSS variables, duplicate icon libraries, unguarded `JSON.parse`, concurrent JWT refresh race conditions, incomplete navbar page titles, inconsistent API paths, and 34 native `alert()`/`confirm()` dialogs.
2. **Frontend**
   - `frontend/package.json` (lines 17, 21): Remove duplicate icon package (`lucide-vue-next` or `@lucide/vue`) and standardize imports in `ProvenancesView.vue`, `SuppliersView.vue`, `UsersView.vue`.
   - Delete unused starter file `frontend/src/components/HelloWorld.vue`.
   - `frontend/src/components/TopNavbar.vue` (lines 131-140): Add missing titles for `provenances`, `fournisseurs`, `paiements`, `utilisateurs`.
   - `frontend/src/views/UsersView.vue` (lines 615-616, 660, 697, 723, 739, 760): Standardize `/accounts/users/` & `/accounts/roles/` → `/auth/users/` & `/auth/roles/`.
   - `frontend/src/composables/useAuth.js` (line 4): Wrap `JSON.parse(localStorage.getItem('user'))` in `try/catch` (clear corrupted entry on failure).
   - `frontend/src/api/client.js` (lines 40-65): Add an `isRefreshing` flag + pending request queue so concurrent `401` responses share one `/auth/refresh/` call instead of racing to logout.
   - `frontend/src/views/ProductsView.vue` (line 696), `PaymentMethodsView.vue`, `ProvenancesView.vue`, `UsersView.vue`: Support both paginated and array DRF responses (`res.data.results ?? res.data`).
   - `frontend/src/views/SalesView.vue` (lines 1461-1474): Guard watchers with `if (!isEditing.value)` so background refetches don't overwrite active edit form fields.
   - Create `frontend/src/composables/useToast.js` + `frontend/src/components/ToastContainer.vue` + `frontend/src/components/ConfirmDialog.vue` and replace all **34** native `alert()` / `confirm()` calls across `ProductsView.vue` (9), `SalesView.vue` (7), `DashboardView.vue` (6), `PaymentMethodsView.vue` (5), `ClientsView.vue` (4), `ProfileView.vue` (2).
   - `frontend/src/views/LoginView.vue`: Associate `<label :for="...">` with matching `id` and `name` attributes on the email and password inputs (Chrome DevTools flagged 2 missing label associations and 2 missing `id`/`name` attributes).
3. **Backend**
   - None.
4. **Database**
   - None.

---

### [x] Task 3.4 — Full Supplier CRUD + Merge Duplicate (`kinguin` → `Kinguin`)
1. **Description**
   `SuppliersView.vue` already has Create/Edit/Delete/Toggle buttons, **but** its Edit/Delete modals are trapped off-screen by `<main class="animate-fade">`, and `FournisseurViewSet.destroy()` blocks deleting any supplier that has orders (`kinguin` has 12 orders vs `Kinguin` with 7) with no way to merge or reassign them. Add full working CRUD + Merge/Reassign, enforce case-insensitive uniqueness on `nom`, and merge `kinguin` into `Kinguin`.
2. **Frontend**
   - `frontend/src/views/SuppliersView.vue`:
     - Migrate Create/Edit, Delete, and new **Merge ("Fusionner vers…")** modals to `BaseModal` / `ConfirmDialog` so every CRUD action opens centered on screen.
     - Add a **Fusionner** action on supplier cards allowing selection of a target supplier to transfer all linked `vente`/`commande` records before deleting the duplicate.
3. **Backend**
   - `backend/sales/serializers.py` (`FournisseurSerializer`): Add case-insensitive uniqueness validation on `nom` (`Fournisseur.objects.filter(nom__iexact=value.strip()).exclude(pk=...)`).
   - `backend/sales/views.py` (`FournisseurViewSet`):
     - Add `@action(detail=True, methods=['post'], url_path='merge')` accepting `target_id`: inside `transaction.atomic()`, reassign all `Vente.fournisseur` and `Commande.fournisseur` from source to target and delete the duplicate supplier.
     - Support optional `reassign_to` query/body param on `destroy()` so deleting an in-use supplier can reassign atomically.
   - Run one-time cleanup after SQLite load: merge `kinguin` (12 orders) into `Kinguin` (7 orders) and verify combined order count (`19` orders).
4. **Database**
   - `fournisseur`, `vente` (`id_fournisseur`), `commande` (`id_fournisseur`).

---

## PHASE 4 — Solo Mode (Hide, Do Not Delete Team/Commission Features)

### [x] Task 4.1 — Add Central `SOLO_MODE` Config & Simplify Navigation, Dashboard & Sales
1. **Description**
   Now that you work alone, team management, roles/points badges, vendor leaderboards, and Media Buyer / Community Manager commission panels clutter every screen. Introduce a single `SOLO_MODE = true` flag so all multi-user/commission UI is cleanly hidden while keeping backend models/endpoints 100% intact for future hiring.
2. **Frontend**
   - Create `frontend/src/config.js` exporting `export const SOLO_MODE = true`.
   - `frontend/src/components/Sidebar.vue` (lines 55-77):
     - Hide `ADMINISTRATION` header & `Équipe & Utilisateurs` (`/utilisateurs`) when `SOLO_MODE` is true.
     - Hide `({{ user?.role?.point || 0 }} pts)` next to user role.
     - Change `Mon Profil & Permissions` → `Mon Profil`.
   - `frontend/src/components/TopNavbar.vue` (lines 32-52): Hide `points-badge` and `sales-restricted-badge` in `SOLO_MODE`.
   - `frontend/src/views/DashboardView.vue`:
     - Hide `Vendeur / Affilié` filter + `Moi` button + active filter pill (lines 20-45, 209-212).
     - Hide CM hero banner (lines 240-264), `Commission Gestionnaire` & `Commission Media Buyer` KPI cards (lines 309-344), CM/MB waterfall deductions (lines 364-455), CM/MB detail tables (lines 458-702), and `Classement des Vendeurs` leaderboard (lines 817-912).
     - Show a clean **4-KPI Solo Executive Row**:
       1. **Chiffre d'affaires** (Total Revenue)
       2. **Marge nette** (Net Profit + margin % badge)
       3. **Ventes réalisées** (Order count + Panier moyen)
       4. **Coût d'achat licences** (Supplier cost + % of revenue)
   - `frontend/src/views/SalesView.vue`:
     - Hide `FILTRER PAR VENDEUR / AFFILIÉ` card (lines 5-35), vendor sort options (lines 222-223), `Vendeur` filter pill (lines 234-237), `Vendeur / Affilié` table column (lines 336-345, 427-432), modal `Vendeur / Affilié *` selector (lines 560-569 — auto-default to logged-in `user.id`), and detail `VENDEUR` block (lines 798-803).
   - `frontend/src/views/ProfileView.vue` (lines 17-20, 35-167): Hide `role-pill`, `HABILITATION & PERMISSIONS` points card, and `Gestion de l'Équipe` table in `SOLO_MODE`.
   - `frontend/src/views/PaymentMethodsView.vue` (line 260): Remove `"par vos media buyers"` from helper text.
   - `frontend/src/views/LoginView.vue` (lines 147-155, 274): Hide vendor admin-approval notice box; remove unused `regRole`.
3. **Backend**
   - None — keep `role`, `utilisateur`, `media_buyer_commission`, `community_manager_commission` models and endpoints untouched so historical data & future hiring work seamlessly.
   - *(Operational note: deactivate active `media_buyer_commission` and `community_manager_commission` rules for 2027 dates so `DashboardView` `revenu_net` reflects 100% solo profit.)*
4. **Database**
   - Read-only / intact: `role`, `utilisateur`, `vente`, `commande`, `media_buyer_commission`, `community_manager_commission`.

---

## PHASE 5 — Senior UI/UX Designer Redesign ("Obsidian Telemetry")

> Aesthetic anchored to `public/logo.png` (Linear / Raycast / Stripe dark-mode polish): solid layered midnight-slate surfaces, crisp `1px` hairlines, restrained Sky Cyan (`#0EA5E9`) primary accent + Emerald (`#10B981`) for money/profit/active states, **zero** heavy blur glassmorphism, **zero** neon glows, **zero** leftover indigo/purple shadows, **zero** emojis in UI chrome.

### [x] Task 5.1 — "Obsidian Telemetry" Design System, Tokens, Typography & Currency Formatter
1. **Description**
   Replace the mismatched neon-cyan + leftover indigo glassmorphism styles, fix missing CSS variables (`--radius-full`, `--primary-color`, `--bg-hover`, `--border-color`), add missing utility classes (currently uncompiled Tailwind names causing loud 16px white captions and `0px` gaps), fix invisible dark-mode date-picker icons, fix collapsed Ariary numbers (`5224000 Ar` → `5 224 000 Ar`), and enforce emoji-free Lucide iconography across all views.
2. **Frontend**
   - `frontend/src/style.css`:
     - Add `color-scheme: dark;` on `:root` and invert styling on `input[type="date"]` / `input[type="datetime-local"]` calendar picker indicators so icons are crisp white.
     - Replace `:root` tokens with the canonical **Obsidian Telemetry** palette:
       - Surfaces (5-step elevation): `--bg-app: #070B14`, `--bg-sidebar: #0B1120`, `--bg-surface-1: #0F172A`, `--bg-surface-2: #151F33`, `--bg-surface-3: #1E293B`, `--bg-input: #0A101F`, `--bg-inset: #080E1A`.
       - Hairlines: `--border-subtle: rgba(148,163,184,0.10)`, `--border-default: rgba(148,163,184,0.16)`, `--border-strong: rgba(148,163,184,0.28)`, `--border-accent: rgba(14,165,233,0.45)`.
       - Brand & Semantics: `--primary: #0EA5E9`, `--primary-hover: #38BDF8`, `--primary-active: #0284C7`, `--primary-soft: rgba(14,165,233,0.12)`, `--primary-border: rgba(14,165,233,0.30)`; `--emerald: #10B981`, `--emerald-text: #34D399`; `--amber: #F59E0B`, `--amber-text: #FBBF24`; `--rose: #F43F5E`, `--rose-text: #FB7185`.
       - Text hierarchy (WCAG AA+): `--text-main: #F1F5F9`, `--text-secondary: #94A3B8`, `--text-muted: #64748B`, `--text-inverse: #070B14`.
       - Radii & Layout: `--radius-xs: 6px`, `--radius-sm: 8px`, `--radius-md: 10px`, `--radius-lg: 14px`, `--radius-xl: 18px`, `--radius-full: 9999px`; `--sidebar-width: 232px`, `--navbar-height: 56px`.
       - Clean shadows (no neon bloom, no `rgba(99,102,241)`): `--shadow-sm`, `--shadow-card`, `--shadow-popover`, `--shadow-modal`, `--focus-ring`.
     - Add canonical button system (`.btn-primary` solid `#0EA5E9`, `.btn-secondary`, `.btn-ghost`, `.btn-danger`, `.btn-sm` `32px`, `.btn-xs` `28px`, `.btn-icon` `30×30px`) and shared global utility classes (`.text-xs/.sm/.base/.lg/.xl`, `.text-muted/.secondary/.primary/.emerald/.amber/.rose`, `.font-medium/.semibold/.bold/.mono`, `.tabular-nums`, `.money`, `.p-0`, `.py-4/.py-6`, `.mt-1..4`, `.mb-1..4`, `.flex/.flex-col/.items-center/.justify-between/.gap-1..3`).
     - Remove `transform` from `.animate-fade` (`fadeIn`) so `<main>` never traps `position: fixed` modals.
   - Create `frontend/src/utils/formatters.js` exporting `formatAriary(value)` (using explicit regular/standard non-breaking `\u00A0` grouping, never U+202F) and `formatNumber(value)`. Replace all duplicated `Intl.NumberFormat` / `.toLocaleString('fr-FR')` calls across `DashboardView.vue`, `SalesView.vue`, `ClientsView.vue`, `ProductsView.vue`, and `ProfileView.vue`.
   - Replace every undefined `--primary-color` / `--bg-hover` / `--border-color` with canonical tokens across `PaymentMethodsView.vue`, `ProductsView.vue`, `SuppliersView.vue`; replace `font-family: monospace;` with `var(--font-mono)` in `ProductsView.vue:1154,1252`; remove inconsistent `.btn-danger` override in `ProvenancesView.vue`.
   - **Iconography Hygiene**: Strip all UI emojis (`🌐`, `💳`, `👤`, `👥`, `🏢`, `📦`, `💰`, `🏷️`, `🕒`, `👑`, `💼`, `💎`, `🎉`, `⚠️`) from `<option>` labels, placeholders, pills, and headings across all views — use Lucide icons (`15–16px`, `stroke-width: 1.75`) exclusively.
3. **Backend**
   - None.
4. **Database**
   - None.

---

### [x] Task 5.2 — Shell (`232px` Sidebar / `56px` TopNavbar), Shared Primitives & Zero-Clip Tables
1. **Description**
   Slim down the persistent navigation chrome, introduce reusable UI primitives (`BaseModal`, `ConfirmDialog`, `ToastContainer`, `PaginationBar`), replace stacked filter walls with a `≤ 52px` single-row toolbar + collapsible `"Plus de filtres"` drawer, and eliminate horizontal `ACTIONS` clipping at `1280px–1440px` across every primary table.
2. **Frontend**
   - `frontend/src/App.vue`: Remove `<AIAssistantDrawer />` and `.animate-fade` transform from `<main>`; set `.page-content` to `padding: 1.25rem 1.75rem 2rem; max-width: 1440px;` (`1152px` usable width at `1440px`). Mount `<ToastContainer />` once at app root.
   - `frontend/src/components/Sidebar.vue`: Width `260px` → **`232px`**, `56px` brand header with clean `32×32px` logo ring, 3 solo groups (`ACTIVITÉ`: Dashboard, Ventes, Produits & Licences, Clients · `CONFIGURATION`: Canaux de provenance, Fournisseurs, Modes de règlement · `COMPTE`: Mon Profil), `3px` left active indicator bar, compact footer (`Admin · Solo`, no `(50 pts)`).
   - `frontend/src/components/TopNavbar.vue`: Height `70px` → **`56px`**, complete `route.name` title map for all 8 routes (no `"Licence Pro"` fallback), compact `Synchroniser` pill + primary `+ Nouvelle Vente` button (`32px`); remove `50 pts | ADMIN` and restriction badges.
   - Create reusable primitives:
     - `frontend/src/components/BaseModal.vue` (`<Teleport to="body">`, sizes `sm:440px / md:540px / lg:720px / xl:940px`, `max-height: 88vh`, **sticky header**, **scrollable body**, **sticky footer**, backdrop click + `Escape` key close).
     - `frontend/src/components/ConfirmDialog.vue` (built on `BaseModal size="sm"`, replaces all native `window.confirm()` and ad-hoc delete modals).
     - `frontend/src/composables/useToast.js` + `frontend/src/components/ToastContainer.vue` (bottom-right, max 3 stacked, semantic `3px` left border, auto-dismiss `3500ms`).
     - `frontend/src/components/PaginationBar.vue` (25 / 50 / 100 rows/page, prev/next, total count).
   - `frontend/src/components/SearchableSelect.vue` & `frontend/src/components/MultiSelectDropdown.vue`: Raise popover `z-index: 1200` for modals, switch to `--bg-surface-2` + `--shadow-popover`, fix undefined `--radius-full`.
   - **Zero-Clip Table Column Budgets** (`padding: 0.65rem 0.75rem`, icon-only `30×30px` `Actions` buttons with tooltips, `position: sticky; right: 0` safety net, right-aligned `.money` columns):
     - `/ventes` (**7 columns, `925px` min width** — fits `1280px` & `1440px`!): `# Réf (100px)` · `Date (120px)` · `Client (minmax 190px)` · `Articles (minmax 160px)` · `Règlement (120px)` · `Total (125px)` · `Actions (110px)`.
     - `/clients` (**7 columns, `915px` min width**): `Client (minmax 200px)` · `Téléphone (140px)` · `Provenance (130px)` · `Ventes (85px)` · `Total cumulé (140px)` · `Inscrit le (110px)` · `Actions (110px)`.
   - Add skeleton pulse loaders (KPI cards, 6 table rows, 6 card placeholders) and unified empty states (`48px` icon well + title + subtitle + primary CTA) across `DashboardView`, `SalesView`, `ClientsView`, `ProductsView`, `SuppliersView`, `PaymentMethodsView`, `ProvenancesView`.
3. **Backend**
   - None.
4. **Database**
   - Read-only: `vente`, `commande`, `client`, `produit`, `fournisseur`, `methode_paiement`, `provenance`.

---

### [x] Task 5.3 — Screen-by-Screen Designer Upgrade Path (All 9 Screens: Before → After)
1. **Description**
   Apply concrete per-screen layout, hierarchy, chart, accessibility, and self-profile fixes across every view so the entire desktop app feels unified, calm, and effortless for a solo founder.
2. **Frontend**
   - **`/login` (`frontend/src/views/LoginView.vue`)**: Single `400px` `--bg-surface-1` card (remove neon blur blobs and indigo glow), remove `Créer un compte` seller-registration tab/notice, `64×64px` logo + hairline ring, clean Email/Password inputs with `<label :for>`, `id`, `name`, solid `#0EA5E9` `"Se connecter"` button.
   - **`/` (`frontend/src/views/DashboardView.vue`)**:
     - Delete duplicate `"Tableau de bord"` H1, Vendeur filter + `"Moi"` button, CM banner/KPIs/tables/modals, Media Buyer KPI/section/modal, `Classement des Vendeurs`.
     - Compact single-row controls (`height: 44px`: period tabs + Provenance/Paiement multi-select + Sync Google Sheet + Refresh).
     - **4-Column Solo KPI Row** (`Chiffre d'affaires`, `Marge nette` + margin %, `Ventes réalisées` + panier moyen, `Coût d'achat licences` + % of CA) — balance card #3 glow.
     - **Charts immediately above the fold** (`1.75fr / 1fr`, `height: 290px`): register Chart.js `Filler` plugin for `Évolution du CA & Marge` area chart; `cutout: '72%'` slim `Répartition par règlement` doughnut with non-clipping right-hand legend (`Ar` + `%`).
     - Bottom 2-col grid: `Top Produits` (ranked bars, single-line `Par CA / Par Qté` toggle) + `Dernières Ventes` 5-row feed (`Voir tout →`). *(If non-solo mode ever toggled on, fix duplicate `3.`/`3.` step numbering & formula badge text.)*
   - **`/ventes` (`frontend/src/views/SalesView.vue`)**:
     - Shrink top chrome from **~430px → ~64px**: single-row toolbar (`Search` · `Tout | Auj. | 7j | Mois` · `Filtres (N)` drawer toggle · `Sort` · compact count/total badge) + collapsible 2-row advanced filter drawer (dates, provenances, règlements, client, fournisseur, min/max). Remove duplicate Provenance filter and duplicate `+ Nouvelle Vente` button in filter row 3.
     - 7-column zero-clip table (`Vendeur` removed, supplier ref folded under `# Réf`, 3 icon-only actions).
     - `Nouvelle Vente` modal (`BaseModal size="xl"`): sticky header/footer (`Total 24px emerald + Annuler + Valider la vente` always visible), clean 3-col top row (`Client`, `Date & heure + Maintenant`, `Règlement + Gérer` — no `Vendeur`), collapsible supplier row with `+ Nouveau` icon button (zero label collision), clean 2-col per-line supplier row, and **stop auto-preselecting first client/product**.
     - `Détails & Guides` modal (`BaseModal size="lg"`): 4-col meta card (no `VENDEUR`), `useToast` copy buttons for activation guides & order IDs.
   - **`/clients` (`frontend/src/views/ClientsView.vue`)**:
     - Single-row toolbar (`Search` · `MultiSelect Provenances` · `Sort` · `Canaux link` · `+ Nouveau Client`), remove duplicate provenance chip bar, 7-column zero-clip table, `BaseModal` (`sm` Create/Edit, `md` Historique) + `ConfirmDialog`.
   - **`/produits` (`frontend/src/views/ProductsView.vue`)**:
     - Single-row toolbar + `minmax(300px, 1fr)` cards: `48×48px` crisp thumbnail, **3-column `--bg-inset` pricing strip** (`Vente` emerald · `Achat` muted · `Marge + %` sky badge), muted `12px` supplier link fallback (fix loud 16px white text), clean footer (`Détails` ghost button + `Tag`/`Pencil`/`Trash2` icons). Migrate all 4 modals to `BaseModal` + `ConfirmDialog`; fix `.badge-drive` pill radius.
   - **`/provenances` (`frontend/src/views/ProvenancesView.vue`)**:
     - Remove duplicate H2, remove scoped `.form-input` override so search magnifying glass stops overlapping `"R"` (`padding-left: 2.4rem`), brighten `"% du portefeuille client"` contrast, compact 3-KPI strip + channel cards (`4px` progress bar), migrate modals to `BaseModal` + `ConfirmDialog`.
   - **`/fournisseurs` (`frontend/src/views/SuppliersView.vue`)**:
     - Remove duplicate H2, fix wrapped header button, replace unstyled filter tabs (`Tous | Actifs | Inactifs`) with crisp segmented pills, align card colors to `--bg-surface-1` (drop mismatched `#111827`/`#06B6D4`), strip modal preset emojis, migrate Create/Edit/Delete/Merge modals to `BaseModal` + `ConfirmDialog`.
   - **`/paiements` (`frontend/src/views/PaymentMethodsView.vue`)**:
     - Remove duplicate H2, fix wrapped header button, restore rounded pills/badges (`--radius-full`, `--primary`), style `"Instructions client & Coordonnées"` as subtle uppercase label, distinct brand icon tints (MVola amber, Orange Money orange, Airtel rose, Espèces emerald, Banque blue), update solo copy (remove `"media buyers"`), migrate modal to `BaseModal` + `ConfirmDialog`.
   - **`/profil` (`frontend/src/views/ProfileView.vue`)**:
     - Fix `0px` vertical card gap (`.profile-content { display: flex; flex-direction: column; gap: 1.25rem; }`), delete `Gestion de l'Équipe` table and `50 Points d'accès` gamification hero, build balanced 2-col grid (**Compte Administrateur** with **Edit Profile & Change Password** form + **Résumé d'activité global** 3 stat tiles), bottom `Mes 10 dernières ventes` card (`Voir tout →`).
   - **Form accessibility across all 9 views**: Add matching `id`, `name`, and `<label for>` attributes to clear Chrome DevTools' 23 unlabeled-field & 41 missing `id`/`name` warnings.
3. **Backend**
   - `backend/accounts/views.py` / `serializers.py`: Ensure `PATCH /api/auth/me/` supports updating own `nom`, `prenom`, `numero`, `email` and changing password securely (`old_password` + `new_password`).
4. **Database**
   - `utilisateur` (self-profile updates); read-only: `vente`, `commande`, `client`, `produit`, `fournisseur`, `methode_paiement`, `provenance`.

---

## PHASE 6 — Live Chrome Visual Audit & Final Verification

### [x] Task 6.1 — Live Chrome Post-Upgrade Verification (Initial Audit Complete — Re-verify After Changes)
1. **Description**
   The initial authenticated live Chrome audit (`1440×900`) is **complete** and all findings + the **Obsidian Telemetry** redesign spec have been folded into Phases 0–5. Re-run this walkthrough after implementing the upgrades to verify visual polish, spacing, contrast, zero clipping, and modal UX on all 9 screens.
2. **Frontend**
   - Inspect `/login`, `/`, `/ventes` (+ `Nouvelle Vente` modal), `/clients` (+ `Nouveau Client` modal), `/produits`, `/provenances`, `/fournisseurs` (+ `Fusionner` modal), `/paiements`, `/profil`.
3. **Backend**
   - Verify all API calls return `200` on port `18765` with zero console/network errors.
4. **Database**
   - Verify live SQLite data displays accurately across all tables.

---

### [x] Task 6.2 — End-to-End Verification & Pre-Reinstall Backup Check
1. **Description**
   Validate Django system checks, backend tests, Vite production build, Electron launch on port `18765` with SQLite (Docker OFF), and confirm Google Drive backup includes `db.sqlite3`, `backup_2026.json`, `.env`, and `media/`.
2. **Frontend**
   - Run `npm --prefix frontend run build` (zero errors).
   - Launch Electron app and verify auto-start/stop of Django on `127.0.0.1:18765`.
3. **Backend**
   - Run `.\backend\.venv\Scripts\python.exe backend\manage.py check` and `backend\manage.py test`.
4. **Database**
   - Verify `backend/db.sqlite3` integrity (`PRAGMA integrity_check;`) and row counts match `backup_2026.json`.

---

## PHASE 7 — Contrast, Offline Fonts, Day/Night Mode & Customer Discounts

### [x] Task 7.1 — WCAG Contrast Fixes, Local Offline Fonts & Day/Night Mode ("Alabaster Telemetry") *(Slice 10)*
1. **Description**
   Apply the Senior UI/UX Designer's post-implementation audit: fix the 2 dark-mode WCAG AA contrast misses (`--text-muted` and `.btn-danger:hover`), bundle `Plus Jakarta Sans` + `JetBrains Mono` (including weight `700`) locally so offline Electron launches in Madagascar never fall back to `Segoe UI`/`Consolas`, switch Hero KPI figures to geometric sans `tabular-nums`, and add a full **`Sombre / Clair / Système`** theme toggle with the companion **Alabaster Telemetry** light palette.
2. **Frontend**
   - **`frontend/package.json` & `frontend/src/main.js`**:
     - Install `@fontsource/plus-jakarta-sans` (`400, 500, 600, 700, 800`) and `@fontsource/jetbrains-mono` (`400, 500, 600, 700`) and import them in `main.js`.
   - **`frontend/index.html`**:
     - Remove external Google Fonts `<link>` tags (or keep offline-first local `@fontsource` only).
     - Add a 5-line inline `<script>` in `<head>` reading `localStorage.getItem('theme')` + `prefers-color-scheme` and setting `document.documentElement.dataset.theme` before Vue mounts (zero cold-start flash).
   - **`frontend/src/composables/useTheme.js` (new)**:
     - Persists `'dark' | 'light' | 'system'` in `localStorage`, listens to `window.matchMedia('(prefers-color-scheme: dark)')`, sets `document.documentElement.dataset.theme`, and exposes `{ themeMode, resolvedTheme, cycleTheme, setTheme }`.
   - **`frontend/src/style.css`**:
     - Dark-mode WCAG fixes: lift `--text-muted` from `#64748B` → **`#7C8EA6`** (`5.34:1` AA on `#0F172A`, keep `--text-placeholder: #64748B` for placeholders/disabled) and deepen `.btn-danger:hover` background from `#F43F5E` → **`#E11D48`** (`4.70:1` AA with `#FFFFFF`).
     - Add `:root[data-theme="light"]` **Alabaster Telemetry** palette (`color-scheme: light`, `--bg-app: #F3F6FA`, `--bg-sidebar: #FFFFFF`, `--bg-surface-1: #FFFFFF`, `--bg-surface-2: #F1F5F9`, `--bg-surface-3: #E2E8F0`, `--bg-input: #FFFFFF`, `--bg-inset: #F8FAFC`, `--bg-navbar`, `--bg-backdrop`, `--primary: #0369A1`, `--emerald-text: #047857`, `--amber-text: #B45309`, `--rose: #E11D48`, `--rose-text: #BE123C`, `--text-main: #0F172A`, `--text-secondary: #475569`, `--text-muted: #5B6B82`, `--text-inverse: #FFFFFF`, light shadows & focus ring).
     - Scope `input[type="date"]` / `input[type="datetime-local"]` calendar icon `filter: invert(...)` strictly to dark mode (`:root:not([data-theme="light"])`).
     - Use `Plus Jakarta Sans` + `tabular-nums` for large `24–28px` Hero KPI figures; keep `JetBrains Mono` (now with crisp weight `700`) for dense table numbers, `#Ref`, phones, order IDs, and guides.
   - **`frontend/src/components/TopNavbar.vue`**:
     - Add compact `32×32px` `.btn-icon` cycling **`Sombre → Clair → Système`** (`Moon`, `Sun`, `Monitor` from `@lucide/vue`) with clear tooltip.
     - Replace hardcoded `rgba(7, 11, 20, 0.92)` with `var(--bg-navbar)`.
   - **Hardcoded dark-color cleanups for Light Mode**:
     - `frontend/src/components/Sidebar.vue`: change `.nav-item.active` text from `#F8FAFC` → `var(--primary-hover)` (or `var(--text-main)`).
     - `frontend/src/components/BaseModal.vue`: replace `rgba(3, 7, 18, 0.78)` with `var(--bg-backdrop)` and `rgba(255,255,255,0.08)` with `var(--bg-surface-3)`.
     - `frontend/src/components/SearchableSelect.vue` & `frontend/src/components/MultiSelectDropdown.vue`: replace hardcoded `#fff`, `#060d19`, `rgba(255,255,255,...)`, and `rgba(0,0,0,0.25)` with semantic CSS tokens.
     - `frontend/src/utils/provenanceHelper.js`: support light-mode text shades (e.g., WhatsApp `#15803D`, Site Web `#0369A1`, Bouche à oreille `#B45309`) so badges stay AA-readable on white.
   - **`frontend/src/views/DashboardView.vue`**:
     - Convert `lineChartOptions` and `doughnutChartOptions` into `computed()` driven by `resolvedTheme` so Chart.js tooltips, tick labels, dashed gridlines, and doughnut borders repaint immediately on theme toggle.
     - Render Hero KPI figures in `Plus Jakarta Sans` + `tabular-nums`.
3. **Backend**
   - None.
4. **Database**
   - None.

---

### [x] Task 7.2 — Per-Line (`Commande`) & Order-Level (`Vente`) Discount System *(Slice 11)*
1. **Description**
   Allow giving clean, audit-proof discounts **per product line (`Commande`) AND/OR on the total order (`Vente`)** without overwriting original catalog selling prices (`prix_unitaire`). Support **3 discount modes** at both levels:
   - **`none`** — no discount
   - **`percent`** — percentage discount (`%`, e.g. `10%`, capped `0–100%`)
   - **`manual_total`** — write the **final desired total price directly in Ar** (e.g., line subtotal `199 000 Ar` → type `180 000 Ar` final, or order subtotal `350 000 Ar` → type `300 000 Ar` final; backend & frontend automatically compute `remise_montant = sous_total - manual_total`)
   - Plus optional **`remise_motif`** on `Vente` (e.g., `"Client fidèle"`, `"Pack Office + Windows"`, `"Promo"`).
   - *(Note: existing `fixed` amount discounts can be supported cleanly too if needed, or keep modes super crisp: `none` | `percent` | `manual_total`.)*
   - Exact math:
     - **Line (`Commande`):** `sous_total_brut = quantite * prix_unitaire` · `remise_montant` clamped to `[0, sous_total_brut]` · **`sous_total = sous_total_brut - remise_montant`**
     - **Order (`Vente`):** `sous_total_articles = Sum(commande.sous_total)` · `remise_montant` clamped to `[0, sous_total_articles]` · **`total = sous_total_articles - remise_montant`**
     - **Net Revenue & Margin:** `CA net = Sum(vente.total)` · `Marge nette = CA net - Sum(quantite * prix_achat)`
2. **Frontend**
   - **`frontend/src/views/SalesView.vue`**:
     - **Per-line discount control** inside `Nouvelle / Modifier Vente` modal (sleek compact toggle on each article row: `Aucune | % | Prix final`, plus quick input showing live derived `−X Ar` or `%` badge and net line subtotal).
     - **Order-level discount bar** right below the articles list: `Aucune | % | Total final (Ar)` + quick `%` chips (`5%`, `10%`, `15%`) + optional `Motif` input (`Client fidèle`, `Pack`, etc.).
     - **Sticky modal footer with live margin guardrail:** show `Sous-total` → `− Remises` (line + order) → **`Total Net à Payer`** + live **`Marge estimée : +X Ar`** pill (turns **amber/rose** warning if total drops below supplier `prix_achat` cost!).
     - **Sales table:** show a subtle `-X%` / `-X Ar` badge under/beside `Total` when any discount applies.
     - **`Détails & Guides` modal:** show exact `Brut → Remise ligne → Sous-total → Remise commande (Motif) → Total Net`.
   - **`frontend/src/views/DashboardView.vue`**:
     - Reflect net discounted CA & margin cleanly (already reads backend KPIs; optionally show subtle `"Remises accordées : X Ar"` meta hint on the `Chiffre d'affaires` KPI card when `total_remises > 0`).
   - **`frontend/src/views/ProfileView.vue`**:
     - Displays net discounted `total` in `total_ca` and `ventes_recentes` seamlessly.
3. **Backend**
   - **`backend/sales/models.py`**:
     - Add on **`Commande`**: `remise_type` (`'none' | 'percent' | 'manual_total'`, default `'none'`), `remise_valeur` (`Decimal(12, 2)`, default `0`), `remise_montant` (`Decimal(12, 2)`, default `0`). Add `sous_total_brut` property and update `sous_total` property = `max(Decimal('0.00'), sous_total_brut - remise_montant)`.
     - Add on **`Vente`**: `remise_type` (`'none' | 'percent' | 'manual_total'`, default `'none'`), `remise_valeur` (`Decimal(12, 2)`, default `0`), `remise_montant` (`Decimal(12, 2)`, default `0`), `remise_motif` (`CharField(max_length=150, blank=True, null=True)`). Add `sous_total` property (`Sum(cmd.sous_total)`) and update `total` property = `max(Decimal('0.00'), sous_total - remise_montant)`.
     - Create single clean migration `0011_vente_commande_remises.py`.
   - **`backend/sales/serializers.py`**:
     - Add shared discount helper `compute_discount(gross_amount, remise_type, remise_valeur)` validating non-negative finite `Decimal`, `0 <= percent <= 100`, `0 <= manual_total <= gross_amount`, and returning exact rounded `(remise_type, remise_valeur, remise_montant)`.
     - Expose & compute discount fields on `CommandeItemInputSerializer`, `CommandeSerializer`, `VenteCreateSerializer` (create & update inside `transaction.atomic()`), and `VenteSerializer`.
   - **`backend/sales/views.py`**:
     - Update `_annotate_vente_total(qs)`: subtract per-line `Commande.remise_montant` and order-level `Vente.remise_montant` (clamped `>= 0` in Python/SQL via `Case/When`) so `montant_min`, `montant_max`, and `ordering=total` remain 100% accurate.
     - Update `DashboardView.get()`: compute `ca_total` = net discounted revenue (`Sum(vente.total)`), `marge_nette` = `ca_total - total_cout_achat`, return `total_remises` in `kpis`, and subtract per-line discounts in `top_produits` CA.
   - **`backend/sales/google_sheets.py`**:
     - Update `calculate_month_financials()` so `ca_total` and `marge_nette` deduct both per-line `Commande.remise_montant` and order-level `Vente.remise_montant`.
   - **`backend/sales/tests.py`**:
     - Add `DiscountCalculationTests` covering: no discount (backwards compatibility), per-line `%`, per-line `manual_total`, order-level `%`, order-level `manual_total`, **combined per-line + order-level discount**, invalid/negative/`>100%`/`manual_total > subtotal` (`400`), `_annotate_vente_total` filtering/sorting with discounts, `DashboardView` net CA/marge/`total_remises`, and `calculate_month_financials`.
4. **Database**
   - `commande` (new columns: `remise_type`, `remise_valeur`, `remise_montant`)
   - `vente` (new columns: `remise_type`, `remise_valeur`, `remise_montant`, `remise_motif`)
   - Migration: `backend/sales/migrations/0011_vente_commande_remises.py` (all existing 2026 rows safely default to `remise_type='none'`, `remise_valeur=0`, `remise_montant=0` — zero historical data altered!).
