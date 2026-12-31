<template>
  <div class="products-view">
    <!-- Compact Single-Row Toolbar -->
    <div class="card toolbar-card">
      <div class="toolbar-row">
        <div class="search-box">
          <label for="products-search" class="sr-only">Rechercher un produit</label>
          <Search :size="15" class="search-icon" aria-hidden="true" />
          <input
            id="products-search"
            name="search"
            v-model="searchQuery"
            @input="onSearchInput"
            type="text"
            class="form-input search-input"
            placeholder="Rechercher une licence, un logiciel..."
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

        <div class="sort-control">
          <label for="products-sort" class="sort-label">
            <SlidersHorizontal :size="13" aria-hidden="true" />
            <span>Trier</span>
          </label>
          <select
            id="products-sort"
            name="sort"
            v-model="sortOption"
            class="form-select sort-select"
            @change="page = 1"
          >
            <option value="nom-asc">Nom (A → Z)</option>
            <option value="nom-desc">Nom (Z → A)</option>
            <option value="prix_actif-desc">Prix vente (décroissant)</option>
            <option value="prix_actif-asc">Prix vente (croissant)</option>
            <option value="prix_achat-desc">Prix achat (décroissant)</option>
            <option value="prix_achat-asc">Prix achat (croissant)</option>
          </select>
        </div>

        <span class="badge badge-neutral count-badge tabular-nums">
          {{ sortedProducts.length }} {{ sortedProducts.length > 1 ? 'produits' : 'produit' }}
        </span>

        <button type="button" class="btn btn-primary btn-sm toolbar-cta" @click="openCreateModal">
          <Plus :size="15" />
          <span>Nouveau Produit</span>
        </button>
      </div>
    </div>

    <!-- Skeleton Loading Grid -->
    <div v-if="loading" class="products-grid" aria-busy="true">
      <div v-for="n in 6" :key="'skel-prod-' + n" class="card product-card">
        <div class="prod-card-top">
          <span class="skeleton-bar" style="width: 48px; height: 48px; border-radius: 10px; flex-shrink: 0;"></span>
          <div class="prod-heading-skel">
            <span class="skeleton-bar" style="width: 72%; height: 15px;"></span>
            <span class="skeleton-bar" style="width: 95%; height: 12px;"></span>
          </div>
        </div>
        <div class="pricing-strip">
          <div class="pricing-col">
            <span class="skeleton-bar" style="width: 36px; height: 10px;"></span>
            <span class="skeleton-bar" style="width: 72px; height: 14px;"></span>
          </div>
          <div class="pricing-col">
            <span class="skeleton-bar" style="width: 34px; height: 10px;"></span>
            <span class="skeleton-bar" style="width: 64px; height: 14px;"></span>
          </div>
          <div class="pricing-col pricing-col-margin">
            <span class="skeleton-bar" style="width: 36px; height: 10px;"></span>
            <span class="skeleton-bar" style="width: 52px; height: 20px; border-radius: 9999px;"></span>
          </div>
        </div>
        <span class="skeleton-bar" style="width: 55%; height: 12px;"></span>
        <div class="prod-card-footer">
          <span class="skeleton-bar" style="width: 82px; height: 28px;"></span>
          <div class="footer-icon-actions">
            <span class="skeleton-bar" style="width: 30px; height: 30px;"></span>
            <span class="skeleton-bar" style="width: 30px; height: 30px;"></span>
            <span class="skeleton-bar" style="width: 30px; height: 30px;"></span>
          </div>
        </div>
      </div>
    </div>

    <!-- Products Grid -->
    <div v-else-if="paginatedProducts.length" class="products-grid">
      <div v-for="prod in paginatedProducts" :key="prod.id" class="card product-card">
        <!-- Top Row: 48x48 Thumbnail + Title & Description -->
        <div class="prod-card-top">
          <div
            v-if="prod.image"
            class="prod-img-box"
            :title="isGoogleDriveUrl(prod.image) ? 'Photo hébergée sur Google Drive' : 'Photo du produit'"
          >
            <img
              :src="resolveImageUrl(prod.image)"
              :alt="prod.nom"
              class="prod-img"
              loading="lazy"
              @error="onCardImageError($event, prod)"
            />
          </div>
          <div v-else class="prod-icon-box" aria-hidden="true">
            <Package :size="20" />
          </div>

          <div class="prod-heading">
            <h3 class="prod-title truncate" :title="prod.nom">{{ prod.nom }}</h3>
            <p class="prod-desc">{{ prod.description || 'Aucune description spécifiée.' }}</p>
          </div>
        </div>

        <!-- 3-Column Pricing Strip -->
        <div class="pricing-strip">
          <div class="pricing-col">
            <span class="pricing-label">Vente</span>
            <span class="money pricing-sale">{{ formatAriary(prod.prix_actif) }}</span>
          </div>
          <div class="pricing-col pricing-col-divider">
            <span class="pricing-label">Achat</span>
            <span class="money pricing-buy">{{ formatAriary(prod.prix_achat) }}</span>
          </div>
          <div class="pricing-col pricing-col-divider pricing-col-margin">
            <span class="pricing-label">Marge</span>
            <span
              class="badge margin-badge tabular-nums"
              :class="getMarginClass(prod)"
            >
              {{ formatMargin(prod) }}
            </span>
          </div>
        </div>

        <!-- Supply Link -->
        <div class="prod-links">
          <a
            v-if="safeHttpUrl(prod.lien_achat)"
            :href="safeHttpUrl(prod.lien_achat)"
            target="_blank"
            rel="noopener noreferrer"
            class="buy-link"
          >
            <ExternalLink :size="13" />
            <span>Lien d'approvisionnement</span>
          </a>
          <span v-else class="no-supply-link text-muted">Pas de lien d'approvisionnement</span>
        </div>

        <!-- Clean Card Footer -->
        <div class="prod-card-footer">
          <button
            type="button"
            class="btn btn-ghost btn-xs"
            title="Fiche détaillée et historique"
            @click="openDetailModal(prod)"
          >
            <Eye :size="14" />
            <span>Détails</span>
          </button>

          <div class="footer-icon-actions">
            <button
              type="button"
              class="btn-icon"
              title="Modifier le prix actif"
              aria-label="Modifier le prix actif"
              @click="openPriceModal(prod)"
            >
              <Tag :size="14" />
            </button>
            <button
              type="button"
              class="btn-icon btn-edit-icon"
              title="Modifier le produit"
              aria-label="Modifier le produit"
              @click="openEditModal(prod)"
            >
              <Pencil :size="14" />
            </button>
            <button
              type="button"
              class="btn-icon btn-danger-icon"
              title="Supprimer le produit"
              aria-label="Supprimer le produit"
              @click="requestDeleteProduct(prod)"
            >
              <Trash2 :size="14" />
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <div v-else class="empty-state card">
      <Package :size="40" class="text-muted" aria-hidden="true" />
      <h3 class="empty-title">Aucun produit trouvé</h3>
      <p class="text-muted text-xs">
        {{ searchQuery.trim() ? 'Aucun produit ne correspond à votre recherche.' : 'Ajoutez un premier produit à votre catalogue.' }}
      </p>
      <div class="empty-actions">
        <button
          v-if="searchQuery.trim()"
          type="button"
          class="btn btn-secondary btn-sm"
          @click="clearSearch"
        >
          Réinitialiser
        </button>
        <button type="button" class="btn btn-primary btn-sm" @click="openCreateModal">
          <Plus :size="15" />
          <span>Nouveau Produit</span>
        </button>
      </div>
    </div>

    <!-- Pagination -->
    <PaginationBar
      v-if="!loading && sortedProducts.length > 0"
      :total="sortedProducts.length"
      v-model:page="page"
      v-model:page-size="pageSize"
    />

    <!-- MODAL: Créer un Produit -->
    <BaseModal
      v-model="showCreateModal"
      title="Nouveau produit"
      subtitle="Renseignez les tarifs, le lien d'approvisionnement et le guide d'activation."
      size="md"
      :persistent="submitting"
    >
      <form id="create-product-form" @submit.prevent="submitCreateProduct" class="modal-form">
        <div class="form-group">
          <label for="create-prod-nom" class="form-label">Nom du produit / licence *</label>
          <input
            id="create-prod-nom"
            name="nom"
            v-model="form.nom"
            required
            type="text"
            class="form-input"
            placeholder="Ex: Windows 11 Pro Retail"
          />
        </div>

        <div class="form-group">
          <label for="create-prod-desc" class="form-label">Description</label>
          <textarea
            id="create-prod-desc"
            name="description"
            v-model="form.description"
            rows="2"
            class="form-textarea"
            placeholder="Détails, compatibilité..."
          ></textarea>
        </div>

        <div class="form-row">
          <div class="form-group">
            <label for="create-prod-prix-achat" class="form-label">Prix d'achat (Ar) *</label>
            <input
              id="create-prod-prix-achat"
              name="prix_achat"
              v-model.number="form.prix_achat"
              required
              type="number"
              step="100"
              min="0"
              class="form-input money"
              placeholder="15000"
            />
          </div>

          <div class="form-group">
            <label for="create-prod-prix-initial" class="form-label">Prix de vente initial (Ar) *</label>
            <input
              id="create-prod-prix-initial"
              name="prix_initial"
              v-model.number="form.prix_initial"
              required
              type="number"
              step="100"
              min="0"
              class="form-input money"
              placeholder="35000"
            />
          </div>
        </div>

        <div class="form-group">
          <label for="create-prod-lien" class="form-label">Lien d'achat fournisseur</label>
          <input
            id="create-prod-lien"
            name="lien_achat"
            v-model="form.lien_achat"
            type="url"
            class="form-input"
            placeholder="https://fournisseur.com/item/..."
          />
        </div>

        <div class="form-group">
          <div class="label-row">
            <label for="create-prod-image" class="form-label">Photo du produit (lien Google Drive ou URL)</label>
            <span v-if="isGoogleDriveUrl(form.image)" class="badge badge-primary">
              <Check :size="11" />
              <span>Google Drive détecté</span>
            </span>
          </div>

          <div class="image-uploader-field">
            <div v-if="imagePreview || form.image" class="preview-container">
              <img
                :src="imagePreview || resolveImageUrl(form.image)"
                alt="Aperçu photo"
                class="image-preview"
                @error="handlePreviewError"
              />
              <button
                type="button"
                class="btn-clear-preview"
                title="Supprimer la photo"
                aria-label="Supprimer la photo"
                @click="clearImage"
              >
                <X :size="12" />
              </button>
            </div>

            <div class="drive-input-wrapper">
              <div class="input-with-icon">
                <Link2 :size="14" class="field-icon text-primary" aria-hidden="true" />
                <input
                  id="create-prod-image"
                  name="image"
                  v-model="form.image"
                  type="text"
                  class="form-input drive-main-input"
                  placeholder="https://drive.google.com/file/d/.../view?usp=sharing"
                  @input="imagePreview = null"
                />
              </div>
              <p class="drive-hint">
                <strong>Google Drive :</strong> Collez le lien de partage avec l'accès défini sur « Tous les utilisateurs disposant du lien ».
              </p>
            </div>

            <div class="upload-options-secondary">
              <span class="text-xs text-muted">Ou importer un fichier local :</span>
              <label for="create-prod-file" class="btn btn-secondary btn-xs upload-btn">
                <Upload :size="12" />
                <span>Fichier local</span>
                <input
                  id="create-prod-file"
                  name="image_file"
                  type="file"
                  accept="image/*"
                  class="hidden-input"
                  @change="onFileChange"
                />
              </label>
            </div>
          </div>
        </div>

        <div class="form-group" style="margin-bottom: 0;">
          <label for="create-prod-activation" class="form-label">Guide d'activation (instructions client)</label>
          <textarea
            id="create-prod-activation"
            name="description_activation"
            v-model="form.description_activation"
            rows="3"
            class="form-textarea"
            placeholder="Ex: 1. Aller dans Paramètres > Activation..."
          ></textarea>
        </div>
      </form>

      <template #footer>
        <button type="button" class="btn btn-secondary btn-sm" :disabled="submitting" @click="showCreateModal = false">
          Annuler
        </button>
        <button type="submit" form="create-product-form" class="btn btn-primary btn-sm" :disabled="submitting">
          <span>{{ submitting ? 'Enregistrement...' : 'Créer le produit' }}</span>
        </button>
      </template>
    </BaseModal>

    <!-- MODAL: Modifier un Produit -->
    <BaseModal
      v-model="showEditModal"
      title="Modifier le produit"
      :subtitle="editForm.nom || 'Mettez à jour les informations de la licence.'"
      size="md"
      :persistent="submitting"
    >
      <form id="edit-product-form" @submit.prevent="submitEditProduct" class="modal-form">
        <div class="form-group">
          <label for="edit-prod-nom" class="form-label">Nom du produit / licence *</label>
          <input
            id="edit-prod-nom"
            name="nom"
            v-model="editForm.nom"
            required
            type="text"
            class="form-input"
            placeholder="Ex: Windows 11 Pro Retail"
          />
        </div>

        <div class="form-group">
          <label for="edit-prod-desc" class="form-label">Description</label>
          <textarea
            id="edit-prod-desc"
            name="description"
            v-model="editForm.description"
            rows="2"
            class="form-textarea"
            placeholder="Détails, compatibilité..."
          ></textarea>
        </div>

        <div class="form-row">
          <div class="form-group">
            <label for="edit-prod-prix-achat" class="form-label">Prix d'achat (Ar) *</label>
            <input
              id="edit-prod-prix-achat"
              name="prix_achat"
              v-model.number="editForm.prix_achat"
              required
              type="number"
              step="100"
              min="0"
              class="form-input money"
              placeholder="15000"
            />
          </div>

          <div class="form-group">
            <label for="edit-prod-prix-vente" class="form-label">Prix de vente actif (Ar) *</label>
            <input
              id="edit-prod-prix-vente"
              name="prix_vente"
              v-model.number="editForm.prix_vente"
              required
              type="number"
              step="100"
              min="0"
              class="form-input money"
              placeholder="35000"
            />
          </div>
        </div>

        <div class="form-group">
          <label for="edit-prod-lien" class="form-label">Lien d'achat fournisseur</label>
          <input
            id="edit-prod-lien"
            name="lien_achat"
            v-model="editForm.lien_achat"
            type="url"
            class="form-input"
            placeholder="https://fournisseur.com/item/..."
          />
        </div>

        <div class="form-group">
          <div class="label-row">
            <label for="edit-prod-image" class="form-label">Photo du produit (lien Google Drive ou URL)</label>
            <span v-if="isGoogleDriveUrl(editForm.image)" class="badge badge-primary">
              <Check :size="11" />
              <span>Google Drive détecté</span>
            </span>
          </div>

          <div class="image-uploader-field">
            <div v-if="editImagePreview || editForm.image" class="preview-container">
              <img
                :src="editImagePreview || resolveImageUrl(editForm.image)"
                alt="Aperçu photo"
                class="image-preview"
                @error="handleEditPreviewError"
              />
              <button
                type="button"
                class="btn-clear-preview"
                title="Supprimer la photo"
                aria-label="Supprimer la photo"
                @click="clearEditImage"
              >
                <X :size="12" />
              </button>
            </div>

            <div class="drive-input-wrapper">
              <div class="input-with-icon">
                <Link2 :size="14" class="field-icon text-primary" aria-hidden="true" />
                <input
                  id="edit-prod-image"
                  name="image"
                  v-model="editForm.image"
                  type="text"
                  class="form-input drive-main-input"
                  placeholder="https://drive.google.com/file/d/.../view?usp=sharing"
                  @input="editImagePreview = null"
                />
              </div>
              <p class="drive-hint">
                <strong>Google Drive :</strong> Collez le lien de partage du fichier photo.
              </p>
            </div>

            <div class="upload-options-secondary">
              <span class="text-xs text-muted">Ou importer un fichier local :</span>
              <label for="edit-prod-file" class="btn btn-secondary btn-xs upload-btn">
                <Upload :size="12" />
                <span>Fichier local</span>
                <input
                  id="edit-prod-file"
                  name="image_file"
                  type="file"
                  accept="image/*"
                  class="hidden-input"
                  @change="onEditFileChange"
                />
              </label>
            </div>
          </div>
        </div>

        <div class="form-group" style="margin-bottom: 0;">
          <label for="edit-prod-activation" class="form-label">Guide d'activation (instructions client)</label>
          <textarea
            id="edit-prod-activation"
            name="description_activation"
            v-model="editForm.description_activation"
            rows="3"
            class="form-textarea"
            placeholder="Ex: 1. Aller dans Paramètres > Activation..."
          ></textarea>
        </div>
      </form>

      <template #footer>
        <button type="button" class="btn btn-secondary btn-sm" :disabled="submitting" @click="showEditModal = false">
          Annuler
        </button>
        <button type="submit" form="edit-product-form" class="btn btn-primary btn-sm" :disabled="submitting">
          <span>{{ submitting ? 'Enregistrement...' : 'Sauvegarder' }}</span>
        </button>
      </template>
    </BaseModal>

    <!-- MODAL: Fiche Détaillée & Historique -->
    <BaseModal
      v-model="showDetailModal"
      size="lg"
      @close="cancelEditingPhotoLink"
    >
      <template #header>
        <div class="detail-modal-header-text">
          <h3 class="detail-modal-title">{{ selectedProduct?.nom }}</h3>
          <p class="detail-modal-subtitle">Créé le {{ formatDate(selectedProduct?.created_at) }}</p>
        </div>
        <div class="detail-modal-header-actions">
          <button
            v-if="selectedProduct"
            type="button"
            class="btn btn-secondary btn-xs"
            @click="openEditModal(selectedProduct)"
          >
            <Pencil :size="12" />
            <span>Modifier</span>
          </button>
          <button
            type="button"
            class="btn-icon"
            aria-label="Fermer"
            title="Fermer"
            @click="showDetailModal = false"
          >
            <X :size="15" />
          </button>
        </div>
      </template>

      <div v-if="selectedProduct" class="detail-grid">
        <!-- Product Photo Header & Controls -->
        <div class="detail-product-photo-card">
          <div class="detail-photo-wrapper">
            <img
              v-if="selectedProduct.image"
              :src="resolveImageUrl(selectedProduct.image)"
              :alt="selectedProduct.nom"
              class="detail-photo-img"
              @error="onCardImageError($event, selectedProduct)"
            />
            <div v-else class="detail-photo-placeholder">
              <Package :size="24" class="text-muted" aria-hidden="true" />
              <span class="text-xs text-muted">Sans photo</span>
            </div>
          </div>

          <div class="detail-photo-info">
            <div class="photo-label-row">
              <span class="text-xs font-semibold text-secondary">Illustration produit</span>
              <span v-if="isGoogleDriveUrl(selectedProduct.image)" class="badge badge-primary">
                Google Drive
              </span>
            </div>

            <div v-if="!editingPhotoLink" class="detail-photo-ctrls">
              <button
                type="button"
                class="btn btn-secondary btn-xs"
                @click="startEditingPhotoLink"
              >
                <Link2 :size="12" />
                <span>{{ selectedProduct.image ? 'Modifier le lien' : 'Ajouter lien Drive' }}</span>
              </button>

              <a
                v-if="selectedProduct.image && isGoogleDriveUrl(selectedProduct.image)"
                :href="getGoogleDriveViewerUrl(selectedProduct.image)"
                target="_blank"
                rel="noopener noreferrer"
                class="btn btn-secondary btn-xs"
              >
                <ExternalLink :size="12" />
                <span>Ouvrir sur Drive</span>
              </a>

              <label for="detail-prod-file" class="btn btn-secondary btn-xs upload-btn">
                <Upload :size="12" />
                <span>{{ uploadingPhoto ? 'Envoi...' : 'Fichier' }}</span>
                <input
                  id="detail-prod-file"
                  name="detail_image_file"
                  type="file"
                  accept="image/*"
                  class="hidden-input"
                  :disabled="uploadingPhoto"
                  @change="handleDetailPhotoUpload"
                />
              </label>

              <button
                v-if="selectedProduct.image"
                type="button"
                class="btn-icon btn-danger-icon"
                title="Supprimer la photo"
                aria-label="Supprimer la photo"
                @click="requestRemoveDetailPhoto"
              >
                <Trash2 :size="13" />
              </button>
            </div>

            <div v-else class="photo-edit-form">
              <label for="detail-photo-link" class="sr-only">Lien Google Drive ou URL d'image</label>
              <div class="input-with-icon">
                <Link2 :size="13" class="field-icon text-primary" aria-hidden="true" />
                <input
                  id="detail-photo-link"
                  name="photo_link"
                  v-model="photoLinkInput"
                  type="text"
                  class="form-input drive-input-inline"
                  placeholder="Collez le lien Google Drive..."
                  @keydown.enter.prevent="savePhotoLink"
                />
              </div>
              <div class="photo-edit-actions">
                <button
                  type="button"
                  class="btn btn-primary btn-xs"
                  :disabled="savingPhotoLink"
                  @click="savePhotoLink"
                >
                  <Check :size="12" />
                  <span>{{ savingPhotoLink ? 'Enregistrement...' : 'Enregistrer' }}</span>
                </button>
                <button type="button" class="btn btn-secondary btn-xs" @click="cancelEditingPhotoLink">
                  Annuler
                </button>
              </div>
            </div>
          </div>
        </div>

        <!-- Guide d'activation -->
        <div class="detail-box">
          <div class="box-header">
            <div class="box-title-group">
              <FileText :size="15" class="text-primary" aria-hidden="true" />
              <h4>Procédure d'activation</h4>
            </div>
            <button type="button" class="btn btn-secondary btn-xs" @click="copyActivationGuide" :disabled="!activationGuide">
              <Copy :size="12" />
              <span>{{ copied ? 'Copié' : 'Copier' }}</span>
            </button>
          </div>
          <div class="activation-content">
            <p v-if="activationGuide">{{ activationGuide }}</p>
            <p v-else class="text-muted italic">Aucun guide d'activation rédigé pour ce produit.</p>
          </div>
        </div>

        <!-- Historique des Prix -->
        <div class="detail-box">
          <div class="box-header">
            <div class="box-title-group">
              <Clock :size="15" class="text-amber" aria-hidden="true" />
              <h4>Historique des tarifs</h4>
            </div>
            <button type="button" class="btn btn-primary btn-xs" @click="openPriceModal(selectedProduct)">
              <Plus :size="12" />
              <span>Nouveau prix</span>
            </button>
          </div>

          <div v-if="selectedProduct.prix_historique?.length" class="price-history-list">
            <div
              v-for="p in selectedProduct.prix_historique"
              :key="p.id"
              class="price-history-row"
              :class="{ 'price-current': p.is_active }"
            >
              <div class="price-history-info">
                <span class="money price-history-val">{{ formatAriary(p.prix) }}</span>
                <span class="price-date tabular-nums">{{ formatDate(p.created_at) }}</span>
              </div>
              <span v-if="p.is_active" class="badge badge-success">Actif</span>
              <span v-else class="badge badge-neutral">Archivé</span>
            </div>
          </div>
          <p v-else class="text-xs text-muted">Aucun historique de prix disponible.</p>
        </div>
      </div>

      <template #footer>
        <button type="button" class="btn btn-secondary btn-sm" @click="showDetailModal = false">
          Fermer
        </button>
      </template>
    </BaseModal>

    <!-- MODAL: Changer Prix Actif -->
    <BaseModal
      v-model="showPriceModal"
      title="Changer le prix actif"
      :subtitle="selectedProduct ? selectedProduct.nom : ''"
      size="sm"
      :persistent="submitting"
    >
      <form id="price-product-form" @submit.prevent="submitChangePrice" class="modal-form">
        <div class="form-group" style="margin-bottom: 0;">
          <label for="change-prod-price" class="form-label">Nouveau prix de vente (Ar) *</label>
          <input
            id="change-prod-price"
            name="prix"
            v-model.number="newPrice"
            required
            type="number"
            step="100"
            min="0"
            class="form-input money"
            placeholder="40000"
          />
          <p v-if="selectedProduct" class="form-hint">
            Prix actuel : <span class="money">{{ formatAriary(selectedProduct.prix_actif) }}</span>
          </p>
        </div>
      </form>

      <template #footer>
        <button type="button" class="btn btn-secondary btn-sm" :disabled="submitting" @click="showPriceModal = false">
          Annuler
        </button>
        <button type="submit" form="price-product-form" class="btn btn-primary btn-sm" :disabled="submitting">
          <span>{{ submitting ? 'Application...' : 'Appliquer' }}</span>
        </button>
      </template>
    </BaseModal>

    <!-- Confirm Dialog (Delete Product / Remove Photo) -->
    <ConfirmDialog
      v-model="confirmDialog.open"
      :title="confirmDialog.title"
      :message="confirmDialog.message"
      :confirm-text="confirmDialog.confirmText"
      cancel-text="Annuler"
      variant="danger"
      :loading="confirmDialog.loading"
      @confirm="executeConfirmAction"
      @cancel="resetConfirmDialog"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import {
  Package,
  Search,
  Plus,
  ExternalLink,
  Eye,
  Tag,
  Trash2,
  X,
  FileText,
  Copy,
  Clock,
  Upload,
  Link2,
  Check,
  SlidersHorizontal,
  Pencil
} from '@lucide/vue'
import apiClient from '../api/client'
import BaseModal from '../components/BaseModal.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import PaginationBar from '../components/PaginationBar.vue'
import { useToast } from '../composables/useToast'
import { formatAriary, safeHttpUrl } from '../utils/formatters'
import {
  resolveImageUrl,
  isGoogleDriveUrl,
  getGoogleDriveViewerUrl,
  getGoogleDriveThumbnailFallback
} from '../utils/imageHelper'

const toast = useToast()

const products = ref([])
const loading = ref(false)
const searchQuery = ref('')
const submitting = ref(false)
const sortOption = ref('nom-asc')

// Pagination
const page = ref(1)
const pageSize = ref(25)

let searchTimeout = null

const sortedProducts = computed(() => {
  if (!Array.isArray(products.value)) return []
  const list = [...products.value]
  const [field, direction] = sortOption.value.split('-')
  const factor = direction === 'asc' ? 1 : -1

  return list.sort((a, b) => {
    switch (field) {
      case 'nom':
        return (a.nom || '').localeCompare(b.nom || '') * factor
      case 'prix_actif':
        return ((Number(a.prix_actif) || 0) - (Number(b.prix_actif) || 0)) * factor
      case 'prix_achat':
        return ((Number(a.prix_achat) || 0) - (Number(b.prix_achat) || 0)) * factor
      default:
        return 0
    }
  })
})

const paginatedProducts = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return sortedProducts.value.slice(start, start + pageSize.value)
})

// Modals & Photos
const showCreateModal = ref(false)
const showEditModal = ref(false)
const showDetailModal = ref(false)
const showPriceModal = ref(false)
const selectedProduct = ref(null)
const activationGuide = ref('')
const newPrice = ref(null)
const copied = ref(false)

const imagePreview = ref(null)
const selectedFile = ref(null)
const uploadingPhoto = ref(false)

const editImagePreview = ref(null)
const editSelectedFile = ref(null)

// Inline Google Drive photo link editor in Detail Modal
const editingPhotoLink = ref(false)
const photoLinkInput = ref('')
const savingPhotoLink = ref(false)

// ConfirmDialog state
const confirmDialog = ref({
  open: false,
  mode: '',
  target: null,
  title: '',
  message: '',
  confirmText: 'Confirmer',
  loading: false
})

const form = ref({
  nom: '',
  description: '',
  image: '',
  prix_achat: '',
  prix_initial: '',
  lien_achat: '',
  description_activation: ''
})

const editForm = ref({
  id: null,
  nom: '',
  description: '',
  image: '',
  prix_achat: 0,
  prix_vente: 0,
  lien_achat: '',
  description_activation: ''
})

function computeMarginPct(prod) {
  const sale = Number(prod?.prix_actif)
  const buy = Number(prod?.prix_achat)
  if (!Number.isFinite(sale) || sale <= 0 || !Number.isFinite(buy)) return null
  return Math.round(((sale - buy) / sale) * 100)
}

function formatMargin(prod) {
  const pct = computeMarginPct(prod)
  if (pct === null) return '—'
  if (pct > 0) return `+${pct}\u00A0%`
  if (pct < 0) return `−${Math.abs(pct)}\u00A0%`
  return '0\u00A0%'
}

function getMarginClass(prod) {
  const pct = computeMarginPct(prod)
  if (pct === null) return 'badge-neutral'
  if (pct < 0) return 'badge-danger'
  return 'badge-primary'
}

function onSearchInput() {
  clearTimeout(searchTimeout)
  searchTimeout = setTimeout(() => {
    page.value = 1
    fetchProducts()
  }, 300)
}

function clearSearch() {
  searchQuery.value = ''
  page.value = 1
  fetchProducts()
}

function onFileChange(e) {
  const file = e.target.files?.[0]
  if (!file) return
  selectedFile.value = file
  const reader = new FileReader()
  reader.onload = (event) => {
    imagePreview.value = event.target.result
    form.value.image = event.target.result
  }
  reader.readAsDataURL(file)
}

function clearImage() {
  selectedFile.value = null
  imagePreview.value = null
  form.value.image = ''
}

function onCardImageError(event, prod) {
  const img = event.target
  if (!img) return
  if (prod?.image && isGoogleDriveUrl(prod.image) && !img.dataset.fallbackTried) {
    img.dataset.fallbackTried = 'true'
    img.src = getGoogleDriveThumbnailFallback(prod.image)
    return
  }
  img.style.display = 'none'
  if (img.parentElement) {
    img.parentElement.classList.add('img-load-failed')
  }
}

function handlePreviewError(event) {
  const img = event.target
  if (!img) return
  if (form.value.image && isGoogleDriveUrl(form.value.image) && !img.dataset.fallbackTried) {
    img.dataset.fallbackTried = 'true'
    img.src = getGoogleDriveThumbnailFallback(form.value.image)
  }
}

function startEditingPhotoLink() {
  photoLinkInput.value = selectedProduct.value?.image || ''
  editingPhotoLink.value = true
}

function cancelEditingPhotoLink() {
  editingPhotoLink.value = false
  photoLinkInput.value = ''
}

async function savePhotoLink() {
  if (!selectedProduct.value) return
  savingPhotoLink.value = true
  try {
    const trimmed = photoLinkInput.value.trim()
    const res = await apiClient.patch(`/produits/${selectedProduct.value.id}/`, {
      image: trimmed
    })
    selectedProduct.value.image = res.data.image
    editingPhotoLink.value = false
    toast.success('Lien de la photo enregistré.')
    await fetchProducts()
  } catch (err) {
    toast.error("Erreur lors de l'enregistrement du lien de l'image.")
  } finally {
    savingPhotoLink.value = false
  }
}

async function handleDetailPhotoUpload(e) {
  const file = e.target.files?.[0]
  if (!file || !selectedProduct.value) return
  uploadingPhoto.value = true
  try {
    const formData = new FormData()
    formData.append('image', file)
    const res = await apiClient.post(`/produits/${selectedProduct.value.id}/upload-image/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    selectedProduct.value.image = res.data.image
    toast.success('Photo téléversée avec succès.')
    await fetchProducts()
  } catch (err) {
    toast.error("Erreur lors de l'envoi de la photo.")
  } finally {
    uploadingPhotoLinkReset(e)
    uploadingPhoto.value = false
  }
}

function uploadingPhotoLinkReset(e) {
  if (e?.target) e.target.value = ''
}

function requestRemoveDetailPhoto() {
  if (!selectedProduct.value) return
  confirmDialog.value = {
    open: true,
    mode: 'photo',
    target: selectedProduct.value,
    title: 'Retirer la photo ?',
    message: `Supprimer l'illustration du produit « ${selectedProduct.value.nom} » ?`,
    confirmText: 'Retirer',
    loading: false
  }
}

function requestDeleteProduct(prod) {
  confirmDialog.value = {
    open: true,
    mode: 'product',
    target: prod,
    title: 'Supprimer ce produit ?',
    message: `Voulez-vous supprimer définitivement « ${prod.nom} » ? Cette action est irréversible.`,
    confirmText: 'Supprimer',
    loading: false
  }
}

function resetConfirmDialog() {
  confirmDialog.value = {
    open: false,
    mode: '',
    target: null,
    title: '',
    message: '',
    confirmText: 'Confirmer',
    loading: false
  }
}

async function executeConfirmAction() {
  const { mode, target } = confirmDialog.value
  if (!target) return
  confirmDialog.value.loading = true

  if (mode === 'photo') {
    try {
      await apiClient.patch(`/produits/${target.id}/`, { image: '' })
      if (selectedProduct.value?.id === target.id) {
        selectedProduct.value.image = ''
      }
      editingPhotoLink.value = false
      photoLinkInput.value = ''
      resetConfirmDialog()
      toast.success('Photo retirée.')
      await fetchProducts()
    } catch (err) {
      confirmDialog.value.loading = false
      toast.error('Erreur lors de la suppression de la photo.')
    }
    return
  }

  if (mode === 'product') {
    try {
      await apiClient.delete(`/produits/${target.id}/`)
      resetConfirmDialog()
      toast.success(`Produit « ${target.nom} » supprimé.`)
      await fetchProducts()
      const maxPage = Math.max(1, Math.ceil(sortedProducts.value.length / pageSize.value))
      if (page.value > maxPage) page.value = maxPage
    } catch (err) {
      confirmDialog.value.loading = false
      toast.error('Impossible de supprimer ce produit car il est lié à des ventes existantes.')
    }
  }
}

async function fetchProducts() {
  loading.value = true
  try {
    const res = await apiClient.get('/produits/', {
      params: searchQuery.value.trim() ? { search: searchQuery.value.trim() } : {}
    })
    products.value = res.data.results ?? res.data ?? []
  } catch (err) {
    console.error('Erreur chargement produits:', err)
    toast.error('Impossible de charger le catalogue des produits.')
  } finally {
    loading.value = false
  }
}

function openCreateModal() {
  form.value = {
    nom: '',
    description: '',
    image: '',
    prix_achat: '',
    prix_initial: '',
    lien_achat: '',
    description_activation: ''
  }
  clearImage()
  showCreateModal.value = true
}

async function submitCreateProduct() {
  submitting.value = true
  try {
    const res = await apiClient.post('/produits/', form.value)
    const newProd = res.data

    if (selectedFile.value && newProd.id) {
      try {
        const formData = new FormData()
        formData.append('image', selectedFile.value)
        await apiClient.post(`/produits/${newProd.id}/upload-image/`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
      } catch (uploadErr) {
        console.warn('Échec upload multipart, conservé en base64:', uploadErr)
      }
    }

    showCreateModal.value = false
    toast.success(`Produit « ${form.value.nom.trim()} » créé.`)
    await fetchProducts()
  } catch (err) {
    toast.error(err.response?.data?.detail || 'Erreur lors de la création du produit.')
  } finally {
    submitting.value = false
  }
}

function onEditFileChange(e) {
  const file = e.target.files?.[0]
  if (!file) return
  editSelectedFile.value = file
  const reader = new FileReader()
  reader.onload = (event) => {
    editImagePreview.value = event.target.result
    editForm.value.image = event.target.result
  }
  reader.readAsDataURL(file)
}

function clearEditImage() {
  editSelectedFile.value = null
  editImagePreview.value = null
  editForm.value.image = ''
}

function handleEditPreviewError(event) {
  const img = event.target
  if (!img) return
  if (editForm.value.image && isGoogleDriveUrl(editForm.value.image) && !img.dataset.fallbackTried) {
    img.dataset.fallbackTried = 'true'
    img.src = getGoogleDriveThumbnailFallback(editForm.value.image)
  }
}

async function openEditModal(prod) {
  if (!prod) return
  editSelectedFile.value = null
  editImagePreview.value = null

  let guide = ''
  if (prod.activations && prod.activations.length > 0) {
    guide = prod.activations[0].description_activation || ''
  } else {
    try {
      const res = await apiClient.get(`/produits/${prod.id}/activation/`)
      guide = res.data.description_activation || ''
    } catch {
      guide = ''
    }
  }

  editForm.value = {
    id: prod.id,
    nom: prod.nom || '',
    description: prod.description || '',
    image: prod.image || '',
    prix_achat: prod.prix_achat !== null && prod.prix_achat !== undefined ? Number(prod.prix_achat) : 0,
    prix_vente: prod.prix_actif !== null && prod.prix_actif !== undefined ? Number(prod.prix_actif) : (Number(prod.prix_achat) || 0),
    lien_achat: prod.lien_achat || '',
    description_activation: guide
  }
  showEditModal.value = true
}

async function submitEditProduct() {
  if (!editForm.value.nom.trim()) return
  submitting.value = true
  try {
    const payload = {
      nom: editForm.value.nom.trim(),
      description: editForm.value.description,
      prix_achat: editForm.value.prix_achat,
      prix_vente: editForm.value.prix_vente,
      prix_initial: editForm.value.prix_vente,
      lien_achat: editForm.value.lien_achat,
      image: editForm.value.image,
      description_activation: editForm.value.description_activation
    }

    const res = await apiClient.patch(`/produits/${editForm.value.id}/`, payload)
    const updatedProd = res.data

    if (editSelectedFile.value && updatedProd.id) {
      try {
        const formData = new FormData()
        formData.append('image', editSelectedFile.value)
        const uploadRes = await apiClient.post(`/produits/${updatedProd.id}/upload-image/`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })
        updatedProd.image = uploadRes.data.image
      } catch (uploadErr) {
        console.warn('Échec upload multipart:', uploadErr)
      }
    }

    showEditModal.value = false
    toast.success(`Produit « ${payload.nom} » mis à jour.`)
    await fetchProducts()

    if (selectedProduct.value && selectedProduct.value.id === updatedProd.id) {
      const refreshed = products.value.find((p) => p.id === updatedProd.id)
      if (refreshed) {
        selectedProduct.value = refreshed
        activationGuide.value = editForm.value.description_activation
      }
    }
  } catch (err) {
    const errData = err.response?.data
    let msg = 'Erreur lors de la modification du produit.'
    if (typeof errData === 'object' && errData !== null) {
      msg = Object.entries(errData)
        .map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`)
        .join(' | ')
    } else if (err.response?.data?.detail) {
      msg = err.response.data.detail
    }
    toast.error(msg)
  } finally {
    submitting.value = false
  }
}

async function openDetailModal(prod) {
  selectedProduct.value = prod
  copied.value = false
  editingPhotoLink.value = false
  showDetailModal.value = true
  try {
    const res = await apiClient.get(`/produits/${prod.id}/activation/`)
    activationGuide.value = res.data.description_activation || ''
  } catch {
    activationGuide.value = ''
  }
}

function openPriceModal(prod) {
  selectedProduct.value = prod
  newPrice.value = prod.prix_actif ?? ''
  showPriceModal.value = true
}

async function submitChangePrice() {
  if (!newPrice.value && newPrice.value !== 0) return
  submitting.value = true
  try {
    await apiClient.post(`/produits/${selectedProduct.value.id}/changer-prix/`, {
      prix: newPrice.value
    })
    showPriceModal.value = false
    toast.success('Prix actif mis à jour.')
    await fetchProducts()
    if (showDetailModal.value && selectedProduct.value) {
      const updated = products.value.find((p) => p.id === selectedProduct.value.id)
      if (updated) selectedProduct.value = updated
    }
  } catch (err) {
    toast.error(err.response?.data?.error || 'Erreur lors de la modification du prix.')
  } finally {
    submitting.value = false
  }
}

async function copyActivationGuide() {
  if (!activationGuide.value) return
  try {
    await navigator.clipboard.writeText(activationGuide.value)
    copied.value = true
    toast.success('Guide copié dans le presse-papiers.')
    setTimeout(() => { copied.value = false }, 2000)
  } catch {
    toast.error('Impossible de copier le guide.')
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
  fetchProducts()
})
</script>

<style scoped>
.products-view {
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

/* Compact Single-Row Toolbar */
.toolbar-card {
  padding: 0.75rem 1rem;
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
  max-width: 360px;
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

.count-badge {
  height: 24px;
  padding: 0 0.6rem;
}

.toolbar-cta {
  margin-left: auto;
}

/* Products Grid */
.products-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 0.9rem;
}

.product-card {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  padding: 1.05rem;
  transition: border-color var(--transition-fast), background-color var(--transition-fast);
}

.product-card:hover {
  border-color: var(--border-default);
}

.prod-card-top {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  min-width: 0;
}

.prod-img-box {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-md);
  overflow: hidden;
  border: 1px solid var(--border-default);
  background: var(--bg-inset);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.prod-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.prod-icon-box {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-md);
  background: var(--primary-soft);
  border: 1px solid var(--primary-border);
  color: var(--primary-hover);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.prod-heading {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.prod-heading-skel {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  padding-top: 0.2rem;
}

.prod-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.3;
}

.prod-desc {
  font-size: 0.78rem;
  color: var(--text-secondary);
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 2.2em;
}

/* 3-Column Pricing Strip */
.pricing-strip {
  display: grid;
  grid-template-columns: 1fr 1fr auto;
  align-items: center;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  padding: 0.55rem 0.7rem;
  gap: 0.5rem;
}

.pricing-col {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
}

.pricing-col-divider {
  border-left: 1px solid var(--border-subtle);
  padding-left: 0.65rem;
}

.pricing-col-margin {
  align-items: flex-end;
}

.pricing-label {
  font-size: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
}

.pricing-sale {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--emerald-text);
}

.pricing-buy {
  font-size: 0.8rem;
  font-weight: 500;
  color: var(--text-secondary);
}

.margin-badge {
  font-family: var(--font-mono);
  font-size: 0.7rem;
  padding: 0.15rem 0.45rem;
}

/* Supply Link */
.prod-links {
  display: flex;
  align-items: center;
  min-height: 18px;
}

.buy-link {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 12px;
  font-weight: 500;
  color: var(--primary-hover);
  text-decoration: none;
}

.buy-link:hover {
  text-decoration: underline;
}

.no-supply-link {
  font-size: 12px;
  line-height: 1.3;
  color: var(--text-muted);
}

/* Footer */
.prod-card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding-top: 0.7rem;
  border-top: 1px solid var(--border-subtle);
  margin-top: auto;
}

.footer-icon-actions {
  display: inline-flex;
  align-items: center;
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

/* Empty State */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 3.5rem 1.5rem;
  gap: 0.5rem;
  text-align: center;
}

.empty-title {
  font-size: 0.98rem;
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

/* Modals Forms */
.modal-form {
  display: flex;
  flex-direction: column;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.85rem;
}

.label-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.image-uploader-field {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.preview-container {
  position: relative;
  width: 84px;
  height: 84px;
  border-radius: var(--radius-md);
  overflow: hidden;
  border: 1px solid var(--border-accent);
  background: var(--bg-inset);
}

.image-preview {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.btn-clear-preview {
  position: absolute;
  top: 4px;
  right: 4px;
  background: var(--bg-inset);
  color: var(--text-main);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-full);
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
}

.btn-clear-preview:hover {
  background: var(--rose);
  border-color: var(--rose);
  color: #FFFFFF;
}

.drive-input-wrapper {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  width: 100%;
}

.input-with-icon {
  position: relative;
  display: flex;
  align-items: center;
  width: 100%;
}

.field-icon {
  position: absolute;
  left: 0.7rem;
  pointer-events: none;
}

.input-with-icon .form-input {
  padding-left: 2.15rem;
}

.drive-main-input {
  width: 100%;
  font-family: var(--font-mono);
  font-size: 0.8rem;
}

.drive-hint {
  font-size: 0.72rem;
  color: var(--text-muted);
  line-height: 1.4;
}

.drive-hint strong {
  color: var(--primary-hover);
}

.upload-options-secondary {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}

.upload-btn {
  cursor: pointer;
}

.hidden-input {
  display: none;
}

/* Detail Modal */
.detail-modal-header-text {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
  flex: 1;
}

.detail-modal-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.3;
}

.detail-modal-subtitle {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.detail-modal-header-actions {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  flex-shrink: 0;
}

.detail-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.detail-product-photo-card {
  grid-column: span 2;
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.9rem 1rem;
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
}

.detail-photo-wrapper {
  width: 72px;
  height: 72px;
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--bg-surface-1);
  border: 1px solid var(--border-default);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.detail-photo-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.detail-photo-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.2rem;
}

.detail-photo-info {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  flex: 1;
  min-width: 0;
}

.photo-label-row {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.detail-photo-ctrls {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  align-items: center;
}

.photo-edit-form {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  width: 100%;
  max-width: 440px;
}

.photo-edit-actions {
  display: flex;
  gap: 0.4rem;
  align-items: center;
}

.drive-input-inline {
  width: 100%;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  min-height: 32px;
  height: 32px;
}

.img-load-failed {
  background: var(--rose-soft) !important;
  border-color: var(--rose-border) !important;
}

.detail-box {
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  min-width: 0;
}

.box-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.box-title-group {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}

.box-title-group h4 {
  font-size: 0.88rem;
  font-weight: 600;
}

.activation-content {
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
  padding: 0.8rem;
  border-radius: var(--radius-sm);
  font-family: var(--font-mono);
  font-size: 0.78rem;
  white-space: pre-wrap;
  line-height: 1.5;
  color: var(--text-secondary);
  max-height: 220px;
  overflow-y: auto;
}

.price-history-list {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  max-height: 220px;
  overflow-y: auto;
}

.price-history-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.5rem 0.7rem;
  background: var(--bg-surface-1);
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-subtle);
}

.price-current {
  border-color: var(--emerald-border);
  background: var(--emerald-soft);
}

.price-history-info {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
}

.price-history-val {
  font-weight: 700;
  font-size: 0.84rem;
  color: var(--text-main);
}

.price-date {
  font-size: 0.72rem;
  color: var(--text-muted);
}

@media (max-width: 640px) {
  .detail-grid {
    grid-template-columns: 1fr;
  }
  .detail-product-photo-card {
    grid-column: span 1;
    flex-direction: column;
    align-items: flex-start;
  }
  .form-row {
    grid-template-columns: 1fr;
  }
}
</style>
