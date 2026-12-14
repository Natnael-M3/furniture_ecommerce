import React, { useState } from "react";
import { FolderPlus, ImagePlus, Layers, PackagePlus, Sparkles, Trash2 } from "lucide-react";
import api, { formatETB, resolveMediaUrl } from "../api/client";

const CATEGORY_PRESETS = {
  sofa: [
    { name: "Size", values: ["Small", "Medium", "Large", "XL"] },
    { name: "Color", values: ["Grey", "Black", "Brown", "Beige"] },
  ],
  bed: [
    { name: "Size", values: ["Single", "Double", "Queen", "King"] },
    { name: "Color", values: ["Walnut", "Oak", "White"] },
  ],
  wardrobe: [
    { name: "Doors", values: ["2-door", "3-door", "4-door"] },
    { name: "Finish", values: ["Oak", "White", "Walnut"] },
  ],
  table: [
    { name: "Shape", values: ["Round", "Square", "Rectangular"] },
    { name: "Seats", values: ["4-Seater", "6-Seater", "8-Seater"] },
  ],
};

function findPresetForCategory(categoryName = "") {
  const lower = categoryName.toLowerCase();
  if (lower.includes("sofa") || lower.includes("sectional") || lower.includes("chair")) return CATEGORY_PRESETS.sofa;
  if (lower.includes("bed") || lower.includes("mattress")) return CATEGORY_PRESETS.bed;
  if (lower.includes("wardrobe") || lower.includes("cabinet") || lower.includes("dresser")) return CATEGORY_PRESETS.wardrobe;
  if (lower.includes("table") || lower.includes("desk")) return CATEGORY_PRESETS.table;
  return CATEGORY_PRESETS.sofa;
}

function matchCategoryFromCodeOrName(codeOrName = "", categories = []) {
  const raw = codeOrName.trim().toLowerCase();
  if (!raw || raw.length < 2) return null;
  const tokens = raw.split(/[^a-z0-9]+/).filter((t) => t.length >= 2);
  if (!tokens.length) return null;

  const ordered = [...categories].sort((a, b) => {
    const aChild = a.parent_category ? 0 : 1;
    const bChild = b.parent_category ? 0 : 1;
    return aChild - bChild;
  });

  for (const token of tokens) {
    const exactOrPrefix = ordered.find((c) => {
      const cname = (c.name || "").toLowerCase();
      const words = cname.split(/\s+/);
      return cname === token || words.some((w) => w.startsWith(token) || token.startsWith(w));
    });
    if (exactOrPrefix) return exactOrPrefix;
  }
  return null;
}

function formatApiError(err, fallback) {
  const data = err?.response?.data;
  if (!data) return fallback;
  if (typeof data.detail === "string") return data.detail;
  const firstKey = Object.keys(data)[0];
  if (firstKey && Array.isArray(data[firstKey])) return data[firstKey][0];
  return JSON.stringify(data);
}

export default function AdminCatalogPanel({ categories, products, onRefresh, onNotice, onError }) {
  const [catForm, setCatForm] = useState({ name: "", parent_category: "", description: "" });
  const [seedingDefaults, setSeedingDefaults] = useState(false);
  const [prodForm, setProdForm] = useState({
    name: "",
    category: "",
    product_code: "",
    description: "",
    is_featured: true,
  });
  const [photoFiles, setPhotoFiles] = useState([]);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [extraPhotoFiles, setExtraPhotoFiles] = useState([]);
  const [attrForm, setAttrForm] = useState({ name: "Size", valuesText: "Small, Medium, Large" });
  const [variantForm, setVariantForm] = useState({
    sku: "",
    selling_price: "",
    height: "",
    width: "",
    depth: "",
    initial_stock: "0",
    initial_unit_cost: "0",
    attribute_value_ids: {},
  });
  const [variantPhoto, setVariantPhoto] = useState(null);

  const selectedProduct = products.find((p) => String(p.id) === String(selectedProductId)) || products[0] || null;
  const parentCategories = categories.filter((c) => !c.parent_category);
  const childCategoriesByParent = parentCategories.map((parent) => ({
    parent,
    children: categories.filter((c) => Number(c.parent_category) === Number(parent.id)),
  }));

  const createCategory = async (e) => {
    e.preventDefault();
    onError("");
    try {
      await api.post("/catalog/categories/", {
        name: catForm.name.trim(),
        parent_category: catForm.parent_category || null,
        description: catForm.description,
        is_active: true,
      });
      setCatForm({ name: "", parent_category: "", description: "" });
      onNotice("Category created.");
      onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not create category."));
    }
  };

  const loadDefaultCategories = async () => {
    onError("");
    setSeedingDefaults(true);
    try {
      const res = await api.post("/catalog/categories/seed-defaults/");
      onNotice(
        `Loaded default furniture categories (${res.data.created_count} created, ${res.data.total_categories} total).`
      );
      onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not load default categories."));
    } finally {
      setSeedingDefaults(false);
    }
  };

  const handleProductCodeChange = (value) => {
    const matched = matchCategoryFromCodeOrName(value, categories) || matchCategoryFromCodeOrName(prodForm.name, categories);
    setProdForm((prev) => ({
      ...prev,
      product_code: value,
      category: matched ? String(matched.id) : prev.category,
    }));
  };

  const handleProductNameChange = (value) => {
    const matched = matchCategoryFromCodeOrName(prodForm.product_code || value, categories);
    setProdForm((prev) => ({
      ...prev,
      name: value,
      category: prev.category || (matched ? String(matched.id) : ""),
    }));
  };

  const handleCategoryPick = (catId) => {
    const chosen = categories.find((c) => String(c.id) === String(catId));
    setProdForm((prev) => {
      if (prev.product_code.trim() || !chosen) {
        return { ...prev, category: catId };
      }
      const prefix = chosen.name.replace(/[^a-zA-Z0-9]+/g, "").slice(0, 6).toUpperCase();
      return { ...prev, category: catId, product_code: `${prefix}-01` };
    });
  };

  const handleAddProductPhotos = (fileList) => {
    const picked = Array.from(fileList || []);
    setPhotoFiles((prev) => [...prev, ...picked].slice(0, 5));
  };

  const removeQueuedPhoto = (idx) => {
    setPhotoFiles((prev) => prev.filter((_, i) => i !== idx));
  };

  const createProduct = async (e) => {
    e.preventDefault();
    onError("");
    try {
      const res = await api.post("/catalog/products/", {
        ...prodForm,
        sales_type: "READY_MADE",
        is_active: true,
      });
      const newProduct = res.data;
      setSelectedProductId(String(newProduct.id));
      setProdForm({ name: "", category: "", product_code: "", description: "", is_featured: true });

      const queuedPhotos = photoFiles.slice(0, 5);
      setPhotoFiles([]);
      let uploadedCount = 0;
      for (let idx = 0; idx < queuedPhotos.length; idx++) {
        const fd = new FormData();
        fd.append("product", newProduct.id);
        fd.append("image", queuedPhotos[idx]);
        fd.append("is_primary", idx === 0 ? "true" : "false");
        fd.append("display_order", String(idx));
        await api.post("/catalog/images/", fd);
        uploadedCount += 1;
      }

      onNotice(
        `Product "${newProduct.name}" created${
          uploadedCount ? ` with ${uploadedCount} photo(s)` : ""
        }. Now define its attributes & variants below.`
      );
      await onRefresh();
    } catch (err) {
      await onRefresh();
      onError(formatApiError(err, "Could not create product or upload photo."));
    }
  };

  const deleteProductImage = async (imgId) => {
    onError("");
    try {
      await api.delete(`/catalog/images/${imgId}/`);
      onNotice("Product photo removed.");
      await onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not delete product photo."));
    }
  };

  const uploadExtraProductPhotos = async (e) => {
    e.preventDefault();
    if (!selectedProduct || !extraPhotoFiles.length) return;
    onError("");
    try {
      const currentGalleryCount = (selectedProduct.images || []).filter((img) => !img.variant).length;
      const remaining = Math.max(0, 5 - currentGalleryCount);
      if (remaining === 0) {
        onError("This product already has the maximum 5 gallery images.");
        return;
      }
      const toUpload = extraPhotoFiles.slice(0, remaining);
      for (let i = 0; i < toUpload.length; i++) {
        const fd = new FormData();
        fd.append("product", selectedProduct.id);
        fd.append("image", toUpload[i]);
        fd.append("is_primary", currentGalleryCount === 0 && i === 0 ? "true" : "false");
        fd.append("display_order", String(currentGalleryCount + i));
        await api.post("/catalog/images/", fd);
      }
      setExtraPhotoFiles([]);
      onNotice(`Uploaded ${toUpload.length} photo(s) for ${selectedProduct.name}.`);
      onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not upload product photos."));
    }
  };

  const applyCategoryPreset = async () => {
    if (!selectedProduct) return;
    onError("");
    try {
      const preset = findPresetForCategory(selectedProduct.category_name);
      for (const item of preset) {
        const attrRes = await api.post("/catalog/attributes/", {
          product: selectedProduct.id,
          name: item.name,
          is_required: true,
        });
        for (const val of item.values) {
          await api.post("/catalog/attribute-values/", {
            attribute: attrRes.data.id,
            value: val,
          });
        }
      }
      onNotice(`Applied ${selectedProduct.category_name} attribute presets (${preset.map((p) => p.name).join(", ")}).`);
      onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not apply preset (some attributes may already exist)."));
    }
  };

  const addCustomAttribute = async (e) => {
    e.preventDefault();
    if (!selectedProduct) return;
    onError("");
    try {
      const attrRes = await api.post("/catalog/attributes/", {
        product: selectedProduct.id,
        name: attrForm.name.trim(),
        is_required: true,
      });
      const vals = attrForm.valuesText.split(",").map((v) => v.trim()).filter(Boolean);
      for (const val of vals) {
        await api.post("/catalog/attribute-values/", {
          attribute: attrRes.data.id,
          value: val,
        });
      }
      onNotice(`Added attribute "${attrForm.name}" with ${vals.length} value(s).`);
      onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not add attribute."));
    }
  };

  const deleteAttribute = async (attrId, attrName) => {
    onError("");
    try {
      await api.delete(`/catalog/attributes/${attrId}/`);
      onNotice(`Deleted attribute "${attrName}".`);
      onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not delete attribute."));
    }
  };

  const deleteAttributeValue = async (valId, valLabel) => {
    onError("");
    try {
      await api.delete(`/catalog/attribute-values/${valId}/`);
      onNotice(`Removed value "${valLabel}".`);
      onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not delete attribute value."));
    }
  };

  const createVariant = async (e) => {
    e.preventDefault();
    if (!selectedProduct) return;
    onError("");
    try {
      const chosenIds = Object.values(variantForm.attribute_value_ids)
        .filter(Boolean)
        .map(Number);
      const res = await api.post("/catalog/variants/", {
        product: selectedProduct.id,
        sku: variantForm.sku.trim(),
        selling_price: variantForm.selling_price,
        height: variantForm.height ? variantForm.height : null,
        width: variantForm.width ? variantForm.width : null,
        depth: variantForm.depth ? variantForm.depth : null,
        attribute_value_ids: chosenIds,
        initial_stock: Number(variantForm.initial_stock || 0),
        initial_unit_cost: variantForm.initial_unit_cost || "0.00",
        is_active: true,
      });
      if (variantPhoto) {
        const fd = new FormData();
        fd.append("product", selectedProduct.id);
        fd.append("variant", res.data.id);
        fd.append("image", variantPhoto);
        fd.append("is_primary", "false");
        await api.post("/catalog/images/", fd);
      }
      setVariantForm({
        sku: "",
        selling_price: "",
        height: "",
        width: "",
        depth: "",
        initial_stock: "0",
        initial_unit_cost: "0",
        attribute_value_ids: {},
      });
      setVariantPhoto(null);
      onNotice(`Variant ${res.data.sku} created with tracked inventory.`);
      onRefresh();
    } catch (err) {
      onError(formatApiError(err, "Could not create variant."));
    }
  };

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        {/* 1. Category / Subcategory Builder */}
        <form onSubmit={createCategory} className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex items-center gap-2 text-lg font-bold">
              <FolderPlus className="h-5 w-5 text-amber-700" /> Add Furniture Category / Type
            </h3>
            <button
              type="button"
              disabled={seedingDefaults}
              onClick={loadDefaultCategories}
              className="rounded-lg border border-amber-700/30 bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-800 hover:bg-amber-100 disabled:opacity-50"
            >
              {seedingDefaults ? "Loading..." : "Load Default Categories"}
            </button>
          </div>
          <p className="text-xs text-stone-500">
            Create main categories (e.g., Seating) or furniture types under a category (e.g., Sofas under Seating).
          </p>
          <input
            required
            placeholder="Category Name (e.g., Sofas, Dining Tables, Wardrobes)"
            value={catForm.name}
            onChange={(e) => setCatForm({ ...catForm, name: e.target.value })}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
          <label className="block text-xs font-semibold text-stone-600">
            Parent Main Category (leave as Top-Level to create a new main category)
          </label>
          <select
            value={catForm.parent_category}
            onChange={(e) => setCatForm({ ...catForm, parent_category: e.target.value })}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          >
            <option value="">Top-Level Main Category</option>
            {parentCategories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <div className="rounded-xl bg-stone-50 p-3 text-xs">
            <div className="font-semibold text-stone-600">
              {catForm.parent_category
                ? `Existing types under ${
                    parentCategories.find((p) => String(p.id) === String(catForm.parent_category))?.name || "selected parent"
                  } (click to select for product):`
                : "Existing Main Categories:"}
            </div>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {(catForm.parent_category
                ? categories.filter((c) => Number(c.parent_category) === Number(catForm.parent_category))
                : parentCategories
              ).map((existing) => (
                <button
                  key={existing.id}
                  type="button"
                  onClick={() => {
                    if (catForm.parent_category) {
                      handleCategoryPick(String(existing.id));
                      onNotice(`Selected "${existing.display_name || existing.name}" in Post Ready-Made Product.`);
                    } else {
                      setCatForm({ ...catForm, parent_category: String(existing.id) });
                    }
                  }}
                  className="rounded-full border border-stone-200 bg-white px-2.5 py-0.5 text-[11px] font-medium text-stone-700 hover:border-amber-700 hover:text-amber-800"
                >
                  {existing.name}
                </button>
              ))}
            </div>
          </div>
          <input
            placeholder="Short description (optional)"
            value={catForm.description}
            onChange={(e) => setCatForm({ ...catForm, description: e.target.value })}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="w-full rounded-lg bg-stone-900 py-2 text-sm font-semibold text-white hover:bg-stone-800"
          >
            Save Category
          </button>
        </form>

        {/* 2. Ready-Made Product + Photo */}
        <form onSubmit={createProduct} className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
          <h3 className="flex items-center gap-2 text-lg font-bold">
            <PackagePlus className="h-5 w-5 text-amber-700" /> Post Ready-Made Product &amp; Photo
          </h3>
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              required
              placeholder="Product Name (e.g., Bole Velvet Sofa)"
              value={prodForm.name}
              onChange={(e) => handleProductNameChange(e.target.value)}
              className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <input
              required
              placeholder="Product Code (e.g., SOFA-02, BED-01)"
              value={prodForm.product_code}
              onChange={(e) => handleProductCodeChange(e.target.value)}
              className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <select
            required
            value={prodForm.category}
            onChange={(e) => handleCategoryPick(e.target.value)}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          >
            <option value="">Select Furniture Type (Parent : Child)...</option>
            {childCategoriesByParent.map(({ parent, children }) => (
              <optgroup key={parent.id} label={parent.name}>
                {children.length ? (
                  children.map((child) => (
                    <option key={child.id} value={child.id}>
                      {parent.name} : {child.name}
                    </option>
                  ))
                ) : (
                  <option value={parent.id}>{parent.name}</option>
                )}
              </optgroup>
            ))}
          </select>
          <textarea
            rows={2}
            placeholder="Product description, timber, upholstery, warranty..."
            value={prodForm.description}
            onChange={(e) => setProdForm({ ...prodForm, description: e.target.value })}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
          <div className="space-y-2">
            <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-stone-300 px-3 py-2 text-xs text-stone-600 hover:bg-stone-50">
              <ImagePlus className="h-4 w-4 text-amber-700" />
              <span>
                {photoFiles.length
                  ? `${photoFiles.length}/5 photo(s) selected (first is primary; optional)`
                  : "Upload up to 5 product photos (optional, for left/right card view)..."}
              </span>
              <input
                type="file"
                multiple
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  handleAddProductPhotos(e.target.files);
                  e.target.value = "";
                }}
              />
            </label>
            {photoFiles.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {photoFiles.map((f, idx) => (
                  <div
                    key={`${f.name}-${idx}`}
                    className="relative flex items-center gap-1.5 rounded-lg border border-stone-200 bg-stone-50 p-1 pr-2 text-[11px] text-stone-700"
                  >
                    <img
                      src={URL.createObjectURL(f)}
                      alt={f.name}
                      className="h-9 w-9 rounded object-cover"
                    />
                    <span className="max-w-[110px] truncate">
                      {idx === 0 ? "★ " : ""}
                      {f.name}
                    </span>
                    <button
                      type="button"
                      onClick={() => removeQueuedPhoto(idx)}
                      className="ml-0.5 font-bold text-rose-600 hover:text-rose-800"
                    >
                      ×
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
          <button
            type="submit"
            className="w-full rounded-lg bg-stone-900 py-2 text-sm font-semibold text-white hover:bg-stone-800"
          >
            Create Product
          </button>
        </form>
      </div>

      {/* 3. Category-Dependent Attributes & Variants Builder */}
      <div className="rounded-2xl border border-stone-200 bg-white p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="flex items-center gap-2 text-lg font-bold">
              <Layers className="h-5 w-5 text-amber-700" /> Configure Attributes (Size, Color, Doors, Shape) &amp; Variants
            </h3>
            <p className="text-xs text-stone-500">
              Select a product, add or delete attributes &amp; values, then create sellable variants with SKU, dimensions, price, and quantity.
            </p>
          </div>
          <select
            value={selectedProduct?.id || ""}
            onChange={(e) => setSelectedProductId(e.target.value)}
            className="rounded-lg border border-stone-300 px-3 py-2 text-sm font-semibold"
          >
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.category_name})
              </option>
            ))}
          </select>
        </div>

        {selectedProduct && (
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-4 rounded-xl bg-stone-50 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-bold">Step A: Attributes for {selectedProduct.name}</span>
                <button
                  type="button"
                  onClick={applyCategoryPreset}
                  className="inline-flex items-center gap-1 rounded-lg bg-amber-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-800"
                >
                  <Sparkles className="h-3.5 w-3.5" /> Auto-Fill {selectedProduct.category_name} Attributes
                </button>
              </div>
              <form onSubmit={addCustomAttribute} className="space-y-2">
                <div className="grid grid-cols-2 gap-2">
                  <input
                    required
                    placeholder="Attribute (e.g., Size, Color, Doors)"
                    value={attrForm.name}
                    onChange={(e) => setAttrForm({ ...attrForm, name: e.target.value })}
                    className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                  <input
                    required
                    placeholder="Values comma-separated (e.g., S, M, L)"
                    value={attrForm.valuesText}
                    onChange={(e) => setAttrForm({ ...attrForm, valuesText: e.target.value })}
                    className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
                <button
                  type="submit"
                  className="rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-xs font-semibold hover:bg-stone-100"
                >
                  + Add Custom Attribute &amp; Values
                </button>
              </form>
              <div className="space-y-2 text-xs">
                {(selectedProduct.attributes || []).map((a) => (
                  <div key={a.id} className="rounded-lg bg-white p-2.5 border border-stone-200 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-stone-900">{a.name}</span>
                      <button
                        type="button"
                        onClick={() => deleteAttribute(a.id, a.name)}
                        title={`Delete attribute ${a.name}`}
                        className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-semibold text-rose-600 hover:bg-rose-50"
                      >
                        <Trash2 className="h-3 w-3" /> Delete
                      </button>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {(a.values || []).length ? (
                        a.values.map((v) => (
                          <span
                            key={v.id}
                            className="inline-flex items-center gap-1 rounded-full bg-stone-100 px-2.5 py-0.5 text-stone-800"
                          >
                            {v.value}
                            <button
                              type="button"
                              aria-label={`Delete ${v.value}`}
                              onClick={() => deleteAttributeValue(v.id, v.value)}
                              className="ml-0.5 font-bold text-rose-600 hover:text-rose-800"
                            >
                              ×
                            </button>
                          </span>
                        ))
                      ) : (
                        <span className="text-stone-400">No values yet</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              <form onSubmit={uploadExtraProductPhotos} className="space-y-2 border-t border-stone-200 pt-3">
                <div className="text-xs font-bold text-stone-700">
                  Product Gallery Photos ({(selectedProduct.images || []).filter((i) => !i.variant).length}/5 uploaded)
                </div>
                {(selectedProduct.images || []).filter((i) => !i.variant).length > 0 && (
                  <div className="flex flex-wrap gap-2">
                    {(selectedProduct.images || [])
                      .filter((i) => !i.variant)
                      .map((img) => (
                        <div key={img.id} className="relative h-14 w-14 overflow-hidden rounded-lg border border-stone-200 bg-white">
                          <img
                            src={resolveMediaUrl(img.image)}
                            alt={selectedProduct.name}
                            className="h-full w-full object-cover"
                          />
                          {img.is_primary && (
                            <span className="absolute left-0.5 top-0.5 rounded bg-amber-600 px-1 text-[9px] font-bold text-white">
                              ★
                            </span>
                          )}
                          <button
                            type="button"
                            onClick={() => deleteProductImage(img.id)}
                            title="Delete photo"
                            className="absolute right-0.5 top-0.5 rounded-full bg-black/70 px-1 text-[10px] font-bold text-white hover:bg-rose-700"
                          >
                            ×
                          </button>
                        </div>
                      ))}
                  </div>
                )}
                <div className="flex flex-wrap items-center gap-2">
                  <label className="flex flex-1 cursor-pointer items-center gap-2 rounded-lg border border-dashed border-stone-300 bg-white px-3 py-1.5 text-xs text-stone-600">
                    <ImagePlus className="h-4 w-4 text-amber-700" />
                    <span>
                      {extraPhotoFiles.length
                        ? `${extraPhotoFiles.length} file(s) ready`
                        : "Add side/angle photos (up to 5 total)..."}
                    </span>
                    <input
                      type="file"
                      multiple
                      accept="image/*"
                      className="hidden"
                      onChange={(e) => {
                        setExtraPhotoFiles(Array.from(e.target.files || []).slice(0, 5));
                        e.target.value = "";
                      }}
                    />
                  </label>
                  <button
                    type="submit"
                    disabled={!extraPhotoFiles.length}
                    className="rounded-lg bg-stone-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-stone-800 disabled:opacity-40"
                  >
                    Upload
                  </button>
                </div>
              </form>
            </div>

            <form onSubmit={createVariant} className="space-y-3 rounded-xl bg-stone-50 p-4">
              <div className="text-sm font-bold">Step B: Add Variant SKU, Price &amp; Stock</div>
              <div className="grid gap-2 sm:grid-cols-2">
                {(selectedProduct.attributes || []).map((attr) => (
                  <div key={attr.id}>
                    <label className="text-[11px] font-semibold uppercase text-stone-500">{attr.name}</label>
                    <select
                      required={attr.is_required}
                      value={variantForm.attribute_value_ids[attr.id] || ""}
                      onChange={(e) =>
                        setVariantForm({
                          ...variantForm,
                          attribute_value_ids: {
                            ...variantForm.attribute_value_ids,
                            [attr.id]: e.target.value,
                          },
                        })
                      }
                      className="mt-0.5 w-full rounded-lg border border-stone-300 bg-white px-2.5 py-1.5 text-sm"
                    >
                      <option value="">Choose {attr.name}...</option>
                      {(attr.values || []).map((v) => (
                        <option key={v.id} value={v.id}>
                          {v.value}
                        </option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">SKU</label>
                  <input
                    required
                    placeholder="e.g., SOFA-LG-GRY"
                    value={variantForm.sku}
                    onChange={(e) => setVariantForm({ ...variantForm, sku: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Selling Price (ETB)</label>
                  <input
                    required
                    type="number"
                    step="0.01"
                    placeholder="e.g., 48000"
                    value={variantForm.selling_price}
                    onChange={(e) => setVariantForm({ ...variantForm, selling_price: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2">
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Height (cm)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    placeholder="e.g., 85"
                    value={variantForm.height}
                    onChange={(e) => setVariantForm({ ...variantForm, height: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Width (cm)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    placeholder="e.g., 220"
                    value={variantForm.width}
                    onChange={(e) => setVariantForm({ ...variantForm, width: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Depth (cm)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    placeholder="e.g., 95"
                    value={variantForm.depth}
                    onChange={(e) => setVariantForm({ ...variantForm, depth: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Quantity</label>
                  <input
                    type="number"
                    min="0"
                    placeholder="Initial Stock Qty"
                    value={variantForm.initial_stock}
                    onChange={(e) => setVariantForm({ ...variantForm, initial_stock: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Unit Cost (ETB)</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    placeholder="Cost per unit"
                    value={variantForm.initial_unit_cost}
                    onChange={(e) => setVariantForm({ ...variantForm, initial_unit_cost: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-1.5 text-sm"
                  />
                </div>
              </div>
              <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-stone-300 bg-white px-3 py-1.5 text-xs text-stone-600">
                <ImagePlus className="h-4 w-4 text-amber-700" />
                <span>{variantPhoto ? `Variant photo: ${variantPhoto.name}` : "Optional variant-specific photo..."}</span>
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => setVariantPhoto(e.target.files?.[0] || null)}
                />
              </label>
              <button
                type="submit"
                className="w-full rounded-lg bg-stone-900 py-2 text-sm font-semibold text-white hover:bg-stone-800"
              >
                Create Variant
              </button>

              {(selectedProduct.variants || []).length > 0 && (
                <div className="pt-2 space-y-1 text-xs">
                  <div className="font-semibold text-stone-600">Existing Variants:</div>
                  {selectedProduct.variants.map((v) => {
                    const dims =
                      v.height || v.width || v.depth
                        ? ` · ${v.height || "—"}×${v.width || "—"}×${v.depth || "—"} cm`
                        : "";
                    return (
                      <div key={v.id} className="flex justify-between rounded bg-white px-2.5 py-1.5 border border-stone-200">
                        <span>
                          {v.sku} · {v.variant_label || "Standard"}
                          {dims}
                        </span>
                        <span className="font-semibold">
                          {formatETB(v.selling_price)} ({v.available_stock} avail)
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}
            </form>
          </div>
        )}
      </div>
    </div>
  );
}
