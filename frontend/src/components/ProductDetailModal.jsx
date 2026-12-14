import React, { useMemo, useState } from "react";
import { AlertCircle, Bell, CheckCircle2, ShoppingBag, Star, X } from "lucide-react";
import api, { formatETB, resolveMediaUrl } from "../api/client";
import ProductImageCarousel from "./ProductImageCarousel";

export default function ProductDetailModal({ product, onClose, onAddedToCart, onRequireAuth, user }) {
  const [selectedAttrs, setSelectedAttrs] = useState(() => {
    const initial = {};
    (product.attributes || []).forEach((attr) => {
      if (attr.values?.length) initial[attr.id] = attr.values[0].id;
    });
    return initial;
  });
  const [qty, setQty] = useState(1);
  const [notifyEmail, setNotifyEmail] = useState(user?.email || "");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const matchedVariant = useMemo(() => {
    const variants = product.variants || [];
    if (!variants.length) return null;
    const chosenIds = Object.values(selectedAttrs);
    if (!chosenIds.length) return variants[0];
    return (
      variants.find((v) => {
        const vIds = (v.attribute_details || []).map((d) => d.value_id);
        return chosenIds.every((id) => vIds.includes(id));
      }) || variants[0]
    );
  }, [product, selectedAttrs]);

  const available = matchedVariant?.available_stock || 0;
  const displayImage = resolveMediaUrl(
    product.images?.find((img) => img.variant === matchedVariant?.id)?.image ||
      product.images?.find((img) => img.is_primary)?.image ||
      product.images?.[0]?.image
  );

  const handleAddToCart = async () => {
    if (!matchedVariant || available <= 0) return;
    if (!user) {
      onRequireAuth?.();
      return;
    }
    setError("");
    setMessage("");
    setBusy(true);
    try {
      await api.post("/cart/items/", {
        product_variant: matchedVariant.id,
        quantity: qty,
      });
      setMessage("Added to cart.");
      onAddedToCart?.();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not add item to cart.");
    } finally {
      setBusy(false);
    }
  };

  const handleNotify = async (e) => {
    e.preventDefault();
    if (!matchedVariant || !notifyEmail) return;
    setError("");
    setMessage("");
    try {
      await api.post("/inventory/restock-alerts/", {
        variant: matchedVariant.id,
        email: notifyEmail,
      });
      setMessage("We will notify you when this variant is back in stock.");
    } catch (err) {
      setError(err.response?.data?.detail || "Could not register restock alert.");
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="relative max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 rounded-full p-2 text-stone-500 hover:bg-stone-100"
        >
          <X className="h-5 w-5" />
        </button>

        <div className="grid gap-6 md:grid-cols-2">
          <div className="flex flex-col justify-between rounded-xl bg-stone-100 p-6">
            <div>
              {product.images?.length > 0 && (
                <div className="mb-4">
                  <ProductImageCarousel
                    images={product.images}
                    alt={product.name}
                    preferredImageUrl={displayImage}
                    heightClass="h-56 rounded-lg"
                    showThumbnails
                  />
                </div>
              )}
              <span className="inline-block rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-900">
                {product.category_name} · Ready-Made
              </span>
              <h2 className="mt-3 text-2xl font-bold text-stone-900">{product.name}</h2>
              <p className="mt-2 text-sm text-stone-600">{product.description}</p>
            </div>
            <div className="mt-6 border-t border-stone-200 pt-4 text-xs text-stone-500 space-y-1">
              <div>Code: {product.product_code} · SKU: {matchedVariant?.sku || "N/A"}</div>
              {(matchedVariant?.height || matchedVariant?.width || matchedVariant?.depth) && (
                <div>
                  Dimensions (H×W×D): {matchedVariant.height || "—"} × {matchedVariant.width || "—"} ×{" "}
                  {matchedVariant.depth || "—"} cm
                </div>
              )}
            </div>
          </div>

          <div className="space-y-4">
            <div className="text-2xl font-bold text-stone-900">
              {matchedVariant ? formatETB(matchedVariant.selling_price) : "Unavailable"}
            </div>

            {(product.attributes || []).map((attr) => (
              <div key={attr.id}>
                <label className="block text-xs font-semibold uppercase tracking-wide text-stone-500">
                  {attr.name}
                </label>
                <div className="mt-1.5 flex flex-wrap gap-2">
                  {(attr.values || []).map((val) => {
                    const active = selectedAttrs[attr.id] === val.id;
                    return (
                      <button
                        key={val.id}
                        type="button"
                        onClick={() => {
                          setSelectedAttrs((prev) => ({ ...prev, [attr.id]: val.id }));
                          setQty(1);
                        }}
                        className={`rounded-lg border px-3 py-1.5 text-sm font-medium transition ${
                          active
                            ? "border-stone-900 bg-stone-900 text-white"
                            : "border-stone-300 bg-white text-stone-700 hover:border-stone-500"
                        }`}
                      >
                        {val.value}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}

            <div className="flex items-center gap-2 pt-1">
              {available > 0 ? (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  {available} available in stock
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-700">
                  <AlertCircle className="h-3.5 w-3.5" />
                  Out of Stock
                </span>
              )}
            </div>

            {available > 0 ? (
              <div className="flex items-center gap-3 pt-2">
                <div className="flex items-center rounded-lg border border-stone-300">
                  <button
                    type="button"
                    onClick={() => setQty((q) => Math.max(1, q - 1))}
                    className="px-3 py-2 text-stone-700 hover:bg-stone-100"
                  >
                    −
                  </button>
                  <span className="w-10 text-center text-sm font-semibold">{qty}</span>
                  <button
                    type="button"
                    onClick={() => setQty((q) => Math.min(available, q + 1))}
                    className="px-3 py-2 text-stone-700 hover:bg-stone-100"
                  >
                    +
                  </button>
                </div>
                <button
                  type="button"
                  disabled={busy}
                  onClick={handleAddToCart}
                  className="flex flex-1 items-center justify-center gap-2 rounded-lg bg-stone-900 px-4 py-2.5 text-sm font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
                >
                  <ShoppingBag className="h-4 w-4" />
                  Add to Cart
                </button>
              </div>
            ) : (
              <form onSubmit={handleNotify} className="space-y-2 rounded-xl border border-stone-200 bg-stone-50 p-3">
                <div className="flex items-center gap-1.5 text-xs font-semibold text-stone-700">
                  <Bell className="h-3.5 w-3.5" /> Notify me when restocked
                </div>
                <div className="flex gap-2">
                  <input
                    type="email"
                    required
                    value={notifyEmail}
                    onChange={(e) => setNotifyEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="flex-1 rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                  />
                  <button
                    type="submit"
                    className="rounded-lg bg-amber-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-800"
                  >
                    Notify Me
                  </button>
                </div>
              </form>
            )}

            {message && <p className="text-sm font-medium text-emerald-700">{message}</p>}
            {error && <p className="text-sm font-medium text-rose-600">{error}</p>}

            <div className="border-t border-stone-200 pt-3 text-xs text-stone-500">
              <div className="flex items-center gap-1 font-semibold text-stone-700">
                <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" /> Verified Purchaser Reviews
              </div>
              <p className="mt-1">Reviews are unlocked automatically once your order is delivered.</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
