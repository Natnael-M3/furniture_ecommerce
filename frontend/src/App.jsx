import React, { useEffect, useState } from "react";
import {
  Armchair,
  Compass,
  Globe2,
  LayoutDashboard,
  Loader2,
  LogOut,
  Pencil,
  RefreshCw,
  Search,
  ShoppingCart,
  Trash2,
  User,
  X,
} from "lucide-react";
import api, { formatETB } from "./api/client";
import ProductDetailModal from "./components/ProductDetailModal";
import ProductImageCarousel from "./components/ProductImageCarousel";
import CustomGalleryPage from "./components/CustomGalleryPage";
import SelectArtsPage from "./components/SelectArtsPage";
import AccountPortalPage from "./components/AccountPortalPage";
import AdminDashboardPage from "./components/AdminDashboardPage";
import AuthModal from "./components/AuthModal";

export default function App() {
  const [page, setPage] = useState("shop");
  const [user, setUser] = useState(null);
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState("");
  const [search, setSearch] = useState("");
  const [activeProduct, setActiveProduct] = useState(null);
  const [cart, setCart] = useState(null);
  const [showAuth, setShowAuth] = useState(false);
  const [authMode, setAuthMode] = useState("login");
  const [paymentBanner, setPaymentBanner] = useState("");
  const [shopNotice, setShopNotice] = useState("");
  const [shopError, setShopError] = useState("");
  const [catalogLoading, setCatalogLoading] = useState(true);
  const [catalogError, setCatalogError] = useState("");
  const [editingProduct, setEditingProduct] = useState(null);

  const loadCatalog = async (catId = selectedCategory, q = search) => {
    setCatalogLoading(true);
    setCatalogError("");
    const params = {};
    if (catId) params.category = catId;
    if (q) params.search = q;
    try {
      const [catRes, prodRes] = await Promise.all([
        api.get("/catalog/categories/"),
        api.get("/catalog/products/", { params }),
      ]);
      setCategories(catRes.data.results || catRes.data || []);
      setProducts(prodRes.data.results || prodRes.data || []);
    } catch (err) {
      setCatalogError(
        err?.response?.data?.detail ||
          "The showroom server is waking up or unreachable. Please wait a moment and try again."
      );
    } finally {
      setCatalogLoading(false);
    }
  };

  const refreshCart = async () => {
    if (!localStorage.getItem("access_token")) return;
    try {
      const res = await api.get("/cart/");
      setCart(res.data);
    } catch {
      setCart(null);
    }
  };

  useEffect(() => {
    loadCatalog();
    const params = new URLSearchParams(window.location.search);
    const txRef = params.get("tx_ref") || params.get("trx_ref");
    if (localStorage.getItem("access_token")) {
      api
        .get("/auth/me/")
        .then((res) => {
          setUser(res.data);
          refreshCart();
          if (txRef) {
            setPage("account");
            api
              .get(`/payments/verify/${txRef}/`)
              .then((vRes) => {
                setPaymentBanner(`Payment ${txRef} verified: ${vRes.data.status}`);
                window.history.replaceState({}, "", window.location.pathname);
              })
              .catch(() => {
                setPaymentBanner(`Could not verify payment ${txRef} yet.`);
              });
          }
        })
        .catch(() => {
          localStorage.removeItem("access_token");
        });
    }
  }, []);

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    setUser(null);
    setCart(null);
    setPage("shop");
  };

  const isAdmin = Boolean(
    user && (user.is_admin_user || user.is_superuser || user.role === "ADMIN")
  );
  const parentCategories = categories.filter((c) => !c.parent_category);
  const cartCount = (cart?.items || []).reduce((acc, i) => acc + i.quantity, 0);

  const openAuth = (mode = "login") => {
    setAuthMode(mode);
    setShowAuth(true);
  };

  const handleDeleteShopProduct = async (e, product) => {
    e.stopPropagation();
    if (!window.confirm(`Delete or deactivate "${product.name}"?`)) return;
    setShopNotice("");
    setShopError("");
    try {
      const res = await api.delete(`/catalog/products/${product.id}/`);
      setShopNotice(
        res.data?.detail || `Deleted "${product.name}" from Ready-Made Shop.`
      );
      if (activeProduct?.id === product.id) setActiveProduct(null);
      if (editingProduct?.id === product.id) setEditingProduct(null);
      await loadCatalog();
    } catch (err) {
      setShopError(
        err?.response?.data?.detail || `Could not delete "${product.name}".`
      );
    }
  };

  const handleSaveEditedProduct = async (e) => {
    e.preventDefault();
    if (!editingProduct) return;
    await api.patch(`/catalog/products/${editingProduct.id}/`, {
      name: editingProduct.name,
      category: editingProduct.category,
      product_code: editingProduct.product_code,
      description: editingProduct.description,
      is_featured: editingProduct.is_featured,
      is_active: editingProduct.is_active,
    });
    setEditingProduct(null);
    loadCatalog();
  };

  return (
    <div className="min-h-screen bg-[#faf7f2] text-stone-900">
      <header className="sticky top-0 z-40 border-b border-stone-200/80 bg-white/95 shadow-xs backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3.5">
          <button
            onClick={() => {
              setPage("shop");
              loadCatalog();
            }}
            className="flex items-center gap-2.5 text-left"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-stone-900 text-amber-400 shadow-sm">
              <Armchair className="h-5 w-5" />
            </div>
            <div>
              <div className="text-lg font-extrabold tracking-tight text-stone-900">ND Furniture</div>
              <div className="text-[11px] font-medium text-stone-500">
                Crafted Ready-Made, Bespoke &amp; Global Arts · ETB
              </div>
            </div>
          </button>

          <nav className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => {
                setPage("shop");
                loadCatalog();
              }}
              className={`rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                page === "shop" ? "bg-stone-900 text-white shadow-sm" : "text-stone-700 hover:bg-stone-100"
              }`}
            >
              Ready-Made Shop
            </button>
            <button
              onClick={() => setPage("custom")}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                page === "custom" ? "bg-stone-900 text-white shadow-sm" : "text-stone-700 hover:bg-stone-100"
              }`}
            >
              <Compass className="h-4 w-4" /> Custom Booking
            </button>
            <button
              onClick={() => setPage("arts")}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                page === "arts" ? "bg-stone-900 text-white shadow-sm" : "text-stone-700 hover:bg-stone-100"
              }`}
            >
              <Globe2 className="h-4 w-4" /> Select Arts
            </button>
            <button
              onClick={() => {
                if (!user) {
                  openAuth("register");
                } else {
                  setPage("account");
                }
              }}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                page === "account" ? "bg-stone-900 text-white shadow-sm" : "text-stone-700 hover:bg-stone-100"
              }`}
            >
              <ShoppingCart className="h-4 w-4" /> Cart &amp; Orders ({cartCount})
            </button>
            {isAdmin && (
              <button
                onClick={() => setPage("admin")}
                className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-sm font-semibold transition ${
                  page === "admin" ? "bg-amber-700 text-white shadow-sm" : "text-amber-800 hover:bg-amber-50"
                }`}
              >
                <LayoutDashboard className="h-4 w-4" /> Admin
              </button>
            )}
            {user ? (
              <button
                onClick={logout}
                className="inline-flex items-center gap-1.5 rounded-xl border border-stone-300 bg-white px-3 py-2 text-xs font-semibold text-stone-700 hover:bg-stone-100"
              >
                <LogOut className="h-3.5 w-3.5" /> {user.full_name}
                <span className="rounded-md bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                  {user.role || (isAdmin ? "ADMIN" : "CUSTOMER")}
                </span>
              </button>
            ) : (
              <button
                onClick={() => openAuth("login")}
                className="inline-flex items-center gap-1.5 rounded-xl bg-amber-700 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-amber-800"
              >
                <User className="h-3.5 w-3.5" /> Sign In
              </button>
            )}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-8">
        {paymentBanner && (
          <div className="mb-6 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-semibold text-emerald-800">
            {paymentBanner}
          </div>
        )}

        {page === "shop" && (
          <div className="space-y-8">
            <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-stone-900 via-stone-800 to-amber-950 p-8 sm:p-10 text-white shadow-lg">
              <div className="max-w-2xl space-y-4">
                <span className="inline-block rounded-full bg-amber-500/20 px-3.5 py-1 text-xs font-semibold text-amber-200">
                  ND Furniture · Addis Ababa Showroom &amp; Workshop
                </span>
                <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
                  Timeless Ready-Made Furniture &amp; Bespoke Craftsmanship
                </h1>
                <p className="text-sm leading-relaxed text-stone-300">
                  Browse ready-to-ship furniture with live warehouse stock and Chapa checkout, explore
                  our International Design Arts collection, or submit a custom booking built to your exact space.
                </p>
                <div className="flex flex-wrap gap-3 pt-1">
                  <button
                    type="button"
                    onClick={() => setPage("arts")}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-amber-600 px-4 py-2.5 text-xs font-semibold text-white shadow hover:bg-amber-500"
                  >
                    <Globe2 className="h-4 w-4" /> Explore Select Arts
                  </button>
                  <button
                    type="button"
                    onClick={() => setPage("custom")}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-white/25 bg-white/10 px-4 py-2.5 text-xs font-semibold text-white hover:bg-white/20"
                  >
                    <Compass className="h-4 w-4" /> Request Custom Build
                  </button>
                </div>
              </div>
            </section>

            {shopNotice && (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm font-medium text-emerald-800">
                {shopNotice}
              </div>
            )}
            {shopError && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-sm font-medium text-rose-700">
                {shopError}
              </div>
            )}

            <div className="flex flex-wrap items-center gap-3">
              <div className="relative flex-1 min-w-[220px]">
                <Search className="absolute left-3.5 top-3 h-4 w-4 text-stone-400" />
                <input
                  value={search}
                  onChange={(e) => {
                    setSearch(e.target.value);
                    loadCatalog(selectedCategory, e.target.value);
                  }}
                  placeholder="Search sofas, beds, tables, or SKUs..."
                  className="w-full rounded-2xl border border-stone-200 bg-white py-2.5 pl-10 pr-4 text-sm shadow-xs focus:border-amber-700 focus:outline-none"
                />
              </div>
              <select
                value={selectedCategory}
                onChange={(e) => {
                  setSelectedCategory(e.target.value);
                  loadCatalog(e.target.value, search);
                }}
                className="rounded-2xl border border-stone-200 bg-white px-4 py-2.5 text-sm shadow-xs focus:border-amber-700 focus:outline-none"
              >
                <option value="">All Categories</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.display_name || c.name}
                  </option>
                ))}
              </select>
              {catalogLoading && products.length > 0 && (
                <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" /> Updating...
                </span>
              )}
            </div>

            {catalogLoading && products.length === 0 ? (
              <div className="space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-200/80 bg-amber-50/90 px-5 py-4">
                  <div className="flex items-center gap-3">
                    <Loader2 className="h-5 w-5 shrink-0 animate-spin text-amber-700" />
                    <div>
                      <div className="text-sm font-bold text-stone-900">
                        Loading ND Furniture collection…
                      </div>
                      <div className="text-xs text-stone-600">
                        Please wait a few seconds while we connect to the showroom server.
                      </div>
                    </div>
                  </div>
                </div>
                <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
                  {[1, 2, 3, 4, 5, 6].map((n) => (
                    <div
                      key={n}
                      className="overflow-hidden rounded-2xl border border-stone-200/80 bg-white shadow-xs animate-pulse"
                    >
                      <div className="h-56 w-full bg-stone-200" />
                      <div className="space-y-3 p-5">
                        <div className="flex justify-between">
                          <div className="h-3 w-20 rounded bg-stone-200" />
                          <div className="h-4 w-16 rounded-full bg-stone-200" />
                        </div>
                        <div className="h-5 w-3/4 rounded bg-stone-200" />
                        <div className="h-3 w-full rounded bg-stone-100" />
                        <div className="h-3 w-2/3 rounded bg-stone-100" />
                        <div className="flex justify-between border-t border-stone-100 pt-3">
                          <div className="h-4 w-28 rounded bg-stone-200" />
                          <div className="h-3 w-16 rounded bg-stone-200" />
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : catalogError && products.length === 0 ? (
              <div className="rounded-2xl border border-rose-200 bg-white p-8 text-center shadow-xs space-y-3">
                <div className="text-base font-bold text-stone-900">Unable to load furniture yet</div>
                <p className="text-sm text-stone-600">{catalogError}</p>
                <button
                  type="button"
                  onClick={() => loadCatalog()}
                  className="inline-flex items-center gap-2 rounded-xl bg-stone-900 px-4 py-2 text-xs font-semibold text-white hover:bg-stone-800"
                >
                  <RefreshCw className="h-3.5 w-3.5" /> Try Again
                </button>
              </div>
            ) : products.length === 0 ? (
              <div className="rounded-2xl border border-stone-200 bg-white p-8 text-center shadow-xs space-y-3">
                <div className="text-base font-bold text-stone-900">No ready-made furniture found</div>
                <p className="text-sm text-stone-500">
                  Try clearing your search or selecting another furniture category.
                </p>
                {(selectedCategory || search) && (
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedCategory("");
                      setSearch("");
                      loadCatalog("", "");
                    }}
                    className="rounded-xl bg-stone-900 px-4 py-2 text-xs font-semibold text-white hover:bg-stone-800"
                  >
                    Show All Furniture
                  </button>
                )}
              </div>
            ) : (
            <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {products.map((product) => (
                <div
                  key={product.id}
                  onClick={() => setActiveProduct(product)}
                  className="cursor-pointer overflow-hidden rounded-2xl border border-stone-200/80 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
                >
                  <ProductImageCarousel
                    images={product.images}
                    alt={product.name}
                    heightClass="h-56"
                  />
                  <div className="p-5">
                    <div className="flex items-center justify-between text-xs font-semibold">
                      <span className="text-amber-800">{product.category_name}</span>
                      {product.total_available_stock > 0 ? (
                        <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-emerald-700">
                          {product.total_available_stock} in stock
                        </span>
                      ) : (
                        <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-rose-700">
                          Out of Stock
                        </span>
                      )}
                    </div>
                    <h3 className="mt-2 text-lg font-bold text-stone-900">{product.name}</h3>
                    <p className="mt-1 line-clamp-2 text-sm text-stone-600">{product.description}</p>
                    <div className="mt-4 flex items-center justify-between border-t border-stone-100 pt-3">
                      <span className="text-base font-bold text-stone-900">
                        {product.min_price ? `From ${formatETB(product.min_price)}` : "See variants"}
                      </span>
                      <span className="text-xs font-semibold text-stone-500">
                        {product.variants?.length || 0} variant(s) →
                      </span>
                    </div>
                    {isAdmin && (
                      <div className="mt-3 flex gap-2 border-t border-stone-100 pt-3">
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            setEditingProduct({ ...product });
                          }}
                          className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl border border-stone-300 px-2.5 py-1.5 text-xs font-semibold text-stone-700 hover:bg-stone-100"
                        >
                          <Pencil className="h-3.5 w-3.5" /> Edit
                        </button>
                        <button
                          type="button"
                          onClick={(e) => handleDeleteShopProduct(e, product)}
                          className="inline-flex flex-1 items-center justify-center gap-1 rounded-xl border border-rose-200 px-2.5 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-50"
                        >
                          <Trash2 className="h-3.5 w-3.5" /> Delete
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
            )}
          </div>
        )}

        {page === "custom" && (
          <CustomGalleryPage
            user={user}
            categories={categories}
            onRequireAuth={() => openAuth("register")}
          />
        )}

        {page === "arts" && (
          <SelectArtsPage user={user} onRequireAuth={() => openAuth("register")} />
        )}

        {page === "account" && (
          <AccountPortalPage user={user} cart={cart} refreshCart={refreshCart} />
        )}

        {page === "admin" && isAdmin && (
          <AdminDashboardPage user={user} onCatalogChange={() => loadCatalog()} />
        )}
      </main>

      {/* Footer: Category Hierarchy shown only when logged in as Admin */}
      {isAdmin ? (
        <footer className="mt-16 border-t border-stone-200 bg-white">
          <div className="mx-auto max-w-7xl px-4 py-10">
            <div className="mb-6 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base font-bold text-stone-900">
                  ND Furniture — Category Hierarchy (Main Category : Child Types)
                </h3>
                <p className="text-xs text-stone-500">
                  Browse ready-made furniture by category or furniture type.
                </p>
              </div>
              <span className="text-xs font-semibold text-stone-500">ND Furniture · ETB</span>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {parentCategories.map((parent) => {
                const children = categories.filter((c) => Number(c.parent_category) === Number(parent.id));
                return (
                  <div key={parent.id} className="rounded-2xl border border-stone-200 bg-[#faf7f2] p-4">
                    <div className="text-sm font-bold text-stone-900">{parent.name}</div>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      {children.length ? (
                        children.map((child) => (
                          <button
                            key={child.id}
                            type="button"
                            onClick={() => {
                              setPage("shop");
                              setSelectedCategory(String(child.id));
                              loadCatalog(String(child.id), search);
                              window.scrollTo({ top: 0, behavior: "smooth" });
                            }}
                            className="rounded-full border border-stone-200 bg-white px-2.5 py-0.5 text-xs font-medium text-stone-700 hover:border-amber-700 hover:text-amber-800"
                          >
                            {child.name}
                          </button>
                        ))
                      ) : (
                        <span className="text-xs text-stone-400">No child types yet</span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </footer>
      ) : (
        <footer className="mt-16 border-t border-stone-200 bg-white py-6 text-center text-xs text-stone-500">
          ND Furniture · Ready-Made, Custom Booking &amp; International Design Arts · ETB
        </footer>
      )}

      {editingProduct && isAdmin && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <form
            onSubmit={handleSaveEditedProduct}
            className="relative w-full max-w-lg rounded-2xl bg-white p-6 shadow-xl space-y-3"
          >
            <button
              type="button"
              onClick={() => setEditingProduct(null)}
              className="absolute right-4 top-4 text-stone-400 hover:text-stone-700"
            >
              <X className="h-5 w-5" />
            </button>
            <h3 className="text-lg font-bold text-stone-900">Edit Ready-Made Product</h3>
            <input
              required
              placeholder="Product Name"
              value={editingProduct.name}
              onChange={(e) => setEditingProduct({ ...editingProduct, name: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <div className="grid grid-cols-2 gap-3">
              <input
                required
                placeholder="Product Code"
                value={editingProduct.product_code}
                onChange={(e) => setEditingProduct({ ...editingProduct, product_code: e.target.value })}
                className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <select
                required
                value={editingProduct.category}
                onChange={(e) => setEditingProduct({ ...editingProduct, category: e.target.value })}
                className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
              >
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.display_name || c.name}
                  </option>
                ))}
              </select>
            </div>
            <textarea
              rows={3}
              value={editingProduct.description || ""}
              onChange={(e) => setEditingProduct({ ...editingProduct, description: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <label className="flex items-center gap-2 text-xs font-semibold text-stone-700">
              <input
                type="checkbox"
                checked={Boolean(editingProduct.is_active)}
                onChange={(e) => setEditingProduct({ ...editingProduct, is_active: e.target.checked })}
              />
              Active in Ready-Made Shop
            </label>
            <button
              type="submit"
              className="w-full rounded-lg bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800"
            >
              Save Changes
            </button>
          </form>
        </div>
      )}

      {activeProduct && (
        <ProductDetailModal
          product={activeProduct}
          user={user}
          onClose={() => setActiveProduct(null)}
          onAddedToCart={refreshCart}
          onRequireAuth={() => {
            setActiveProduct(null);
            openAuth("register");
          }}
        />
      )}

      {showAuth && (
        <AuthModal
          initialMode={authMode}
          onClose={() => setShowAuth(false)}
          onSuccess={(u) => {
            setUser(u);
            refreshCart();
            if (u?.is_admin_user || u?.is_superuser || u?.role === "ADMIN") {
              setPage("admin");
            }
          }}
        />
      )}
    </div>
  );
}
