import React, { useEffect, useState } from "react";
import {
  BarChart3,
  Boxes,
  Check,
  CheckCircle2,
  Download,
  Globe2,
  Hammer,
  ImagePlus,
  Layers,
  PhoneCall,
  PlusCircle,
  Receipt,
  X,
} from "lucide-react";
import api, { formatETB, resolveMediaUrl } from "../api/client";
import AdminCatalogPanel from "./AdminCatalogPanel";
import AdminInventoryPanel from "./AdminInventoryPanel";

const PRODUCTION_NEXT = {
  QUOTATION_ACCEPTED: { next: "IN_PRODUCTION", label: "Start Production" },
  DEPOSIT_PAID: { next: "IN_PRODUCTION", label: "Start Production" },
  IN_PRODUCTION: { next: "QUALITY_CHECK", label: "Move to Quality Check" },
  QUALITY_CHECK: { next: "READY", label: "Mark Ready for Delivery" },
  READY: { next: "DELIVERED", label: "Mark Delivered" },
};

export default function AdminDashboardPage({ user, onCatalogChange }) {
  const [tab, setTab] = useState("catalog");
  const [report, setReport] = useState(null);
  const [expenses, setExpenses] = useState([]);
  const [expenseCats, setExpenseCats] = useState([]);
  const [customRequests, setCustomRequests] = useState([]);
  const [customOrders, setCustomOrders] = useState([]);
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [customDesigns, setCustomDesigns] = useState([]);
  const [designArts, setDesignArts] = useState([]);
  const [artBookings, setArtBookings] = useState([]);
  const [artAgreePrices, setArtAgreePrices] = useState({});

  const [newExpense, setNewExpense] = useState({
    category: "",
    description: "",
    amount: "",
    frequency: "MONTHLY",
    expense_date: new Date().toISOString().slice(0, 10),
    start_date: new Date().toISOString().slice(0, 10),
  });
  const [quoteForm, setQuoteForm] = useState({
    request: "",
    material_cost: "25000",
    labor_cost: "10000",
    other_cost: "2000",
    delivery_cost: "1500",
    total_amount: "38500",
    deposit_amount: "19250",
    valid_until: new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10),
    admin_notes: "",
  });
  const [contactNotes, setContactNotes] = useState({});
  const [designForm, setDesignForm] = useState({
    name: "",
    category: "",
    description: "",
    reference_url: "",
  });
  const [designImage, setDesignImage] = useState(null);
  const [artForm, setArtForm] = useState({
    title: "",
    origin_country: "Italy",
    category: "",
    description: "",
    estimated_price: "",
    lead_time_days: "21",
  });
  const [artImage, setArtImage] = useState(null);
  const [notice, setNotice] = useState("");
  const [errorMsg, setErrorMsg] = useState("");

  const loadAll = async () => {
    const results = await Promise.allSettled([
      api.get("/finance/reports/profitability/"),
      api.get("/finance/expenses/"),
      api.get("/finance/expense-categories/"),
      api.get("/custom-furniture/requests/"),
      api.get("/catalog/categories/"),
      api.get("/catalog/products/"),
      api.get("/custom-furniture/designs/"),
      api.get("/custom-furniture/orders/"),
      api.get("/custom-furniture/arts/"),
      api.get("/custom-furniture/art-bookings/"),
    ]);

    const unwrap = (res) => (res.status === "fulfilled" ? res.value.data : null);
    const listOf = (data) => (data ? data.results || data || [] : null);

    const reportData = unwrap(results[0]);
    if (reportData) setReport(reportData);
    const expData = listOf(unwrap(results[1]));
    if (expData) setExpenses(expData);
    const expCatData = listOf(unwrap(results[2]));
    if (expCatData) setExpenseCats(expCatData);
    const reqData = listOf(unwrap(results[3]));
    if (reqData) setCustomRequests(reqData);
    const catData = listOf(unwrap(results[4]));
    if (catData) setCategories(catData);
    const prodData = listOf(unwrap(results[5]));
    if (prodData) setProducts(prodData);
    const designData = listOf(unwrap(results[6]));
    if (designData) setCustomDesigns(designData);
    const orderData = listOf(unwrap(results[7]));
    if (orderData) setCustomOrders(orderData);
    const artData = listOf(unwrap(results[8]));
    if (artData) setDesignArts(artData);
    const bookingData = listOf(unwrap(results[9]));
    if (bookingData) setArtBookings(bookingData);

    const catFailure = results[4].status === "rejected" ? results[4].reason : null;
    if (catFailure) {
      setErrorMsg(
        catFailure?.response?.data?.detail || "Could not load furniture categories from the backend."
      );
    }
    await onCatalogChange?.();
  };

  useEffect(() => {
    loadAll();
  }, []);

  const createExpense = async (e) => {
    e.preventDefault();
    setErrorMsg("");
    await api.post("/finance/expenses/", newExpense);
    setNotice("Operating expense saved.");
    loadAll();
  };

  const updateQuoteCostField = (field, value) => {
    setQuoteForm((prev) => {
      const updated = { ...prev, [field]: value };
      const sum =
        Number(updated.material_cost || 0) +
        Number(updated.labor_cost || 0) +
        Number(updated.other_cost || 0) +
        Number(updated.delivery_cost || 0);
      updated.total_amount = String(sum);
      updated.deposit_amount = String((sum * 0.5).toFixed(2));
      return updated;
    });
  };

  const markCustomerContacted = async (reqId) => {
    setErrorMsg("");
    await api.patch(`/custom-furniture/requests/${reqId}/admin-update/`, {
      status: "CONTACTED",
      admin_notes: contactNotes[reqId] || "Contacted customer to confirm dimensions and materials.",
    });
    setNotice("Request marked as Customer Contacted. You can now prepare the quotation.");
    loadAll();
  };

  const createAndSendQuotation = async (e) => {
    e.preventDefault();
    setErrorMsg("");
    try {
      const res = await api.post("/custom-furniture/quotations/", quoteForm);
      await api.post(`/custom-furniture/quotations/${res.data.id}/send/`);
      setNotice(`Quotation ${res.data.quotation_number} created and sent to customer for review.`);
      loadAll();
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || "Could not create quotation.");
    }
  };

  const advanceCustomOrderStatus = async (orderId, nextStatus) => {
    setErrorMsg("");
    await api.patch(`/custom-furniture/orders/${orderId}/production-status/`, {
      production_status: nextStatus,
    });
    setNotice(`Custom order updated to ${nextStatus}.`);
    loadAll();
  };

  const createCustomDesign = async (e) => {
    e.preventDefault();
    setErrorMsg("");
    try {
      const fd = new FormData();
      fd.append("name", designForm.name);
      fd.append("category", designForm.category);
      fd.append("description", designForm.description);
      if (designForm.reference_url) fd.append("reference_url", designForm.reference_url);
      if (designImage) fd.append("cover_image", designImage);
      fd.append("is_active", "true");
      await api.post("/custom-furniture/designs/", fd);
      setDesignForm({ name: "", category: "", description: "", reference_url: "" });
      setDesignImage(null);
      setNotice("Custom design inspiration published to gallery.");
      loadAll();
    } catch (err) {
      setErrorMsg(JSON.stringify(err.response?.data || "Could not publish custom design."));
    }
  };

  const createDesignArt = async (e) => {
    e.preventDefault();
    setErrorMsg("");
    try {
      const fd = new FormData();
      fd.append("title", artForm.title);
      fd.append("origin_country", artForm.origin_country);
      if (artForm.category) fd.append("category", artForm.category);
      fd.append("description", artForm.description);
      if (artForm.estimated_price) fd.append("estimated_price", artForm.estimated_price);
      fd.append("lead_time_days", artForm.lead_time_days || "21");
      if (artImage) fd.append("image", artImage);
      fd.append("is_active", "true");
      await api.post("/custom-furniture/arts/", fd);
      setArtForm({ title: "", origin_country: "Italy", category: "", description: "", estimated_price: "", lead_time_days: "21" });
      setArtImage(null);
      setNotice("International Design Art published to Select Arts gallery.");
      loadAll();
    } catch (err) {
      setErrorMsg(JSON.stringify(err.response?.data || "Could not publish design art."));
    }
  };

  const acceptArtBooking = async (bookingId) => {
    setErrorMsg("");
    await api.post(`/custom-furniture/art-bookings/${bookingId}/accept/`, {
      agreed_price: artAgreePrices[bookingId] || undefined,
      admin_notes: "Accepted by ND Furniture Admin.",
    });
    setNotice("Design Art booking accepted.");
    loadAll();
  };

  const rejectArtBooking = async (bookingId) => {
    setErrorMsg("");
    await api.post(`/custom-furniture/art-bookings/${bookingId}/reject/`, {
      admin_notes: "Currently unavailable.",
    });
    setNotice("Design Art booking rejected.");
    loadAll();
  };

  const updateArtBookingStatus = async (bookingId, nextStatus) => {
    setErrorMsg("");
    await api.patch(`/custom-furniture/art-bookings/${bookingId}/status/`, { status: nextStatus });
    setNotice(`Art booking updated to ${nextStatus}.`);
    loadAll();
  };

  const tabs = [
    { id: "catalog", label: "Catalog & Products", icon: Layers },
    { id: "arts", label: "Select Arts & Bookings", icon: Globe2 },
    { id: "designs", label: "Custom Designs", icon: ImagePlus },
    { id: "inventory", label: "Inventory (In/Out)", icon: Boxes },
    { id: "custom", label: "Custom Bookings", icon: Hammer },
    { id: "expenses", label: "Expenses & Rent", icon: Receipt },
    { id: "finance", label: "Profitability", icon: BarChart3 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl bg-gradient-to-r from-stone-900 via-stone-800 to-amber-950 p-6 text-white shadow-md">
        <div>
          <h2 className="text-2xl font-bold">ND Furniture — Admin Management</h2>
          <p className="text-sm text-stone-300">
            Manage ready-made catalog, stock in/out &amp; raw materials, international design arts, custom bookings, and profit.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {tabs.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                onClick={() => setTab(item.id)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-semibold ${
                  tab === item.id ? "bg-amber-600 text-white" : "bg-stone-800 text-stone-200 hover:bg-stone-700"
                }`}
              >
                <Icon className="h-3.5 w-3.5" /> {item.label}
              </button>
            );
          })}
        </div>
      </div>

      {notice && <div className="rounded-xl bg-emerald-50 p-3 text-sm font-medium text-emerald-800">{notice}</div>}
      {errorMsg && <div className="rounded-xl bg-rose-50 p-3 text-sm font-medium text-rose-700">{errorMsg}</div>}

      {tab === "catalog" && (
        <AdminCatalogPanel
          categories={categories}
          products={products}
          onRefresh={loadAll}
          onNotice={setNotice}
          onError={setErrorMsg}
        />
      )}

      {tab === "arts" && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            <form onSubmit={createDesignArt} className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
              <h3 className="flex items-center gap-2 text-lg font-bold">
                <Globe2 className="h-5 w-5 text-amber-700" /> Post International Design Art
              </h3>
              <input
                required
                placeholder="Design Art Title (e.g., Italian Bouclé Lounge Sofa)"
                value={artForm.title}
                onChange={(e) => setArtForm({ ...artForm, title: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <div className="grid grid-cols-2 gap-3">
                <input
                  required
                  placeholder="Origin Country (e.g., Italy, Turkey, Japan)"
                  value={artForm.origin_country}
                  onChange={(e) => setArtForm({ ...artForm, origin_country: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
                <select
                  value={artForm.category}
                  onChange={(e) => setArtForm({ ...artForm, category: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                >
                  <option value="">Select Category (optional)</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.display_name || c.name}
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  step="0.01"
                  placeholder="Guide Price (ETB)"
                  value={artForm.estimated_price}
                  onChange={(e) => setArtForm({ ...artForm, estimated_price: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
                <input
                  type="number"
                  min="1"
                  placeholder="Lead Time (days)"
                  value={artForm.lead_time_days}
                  onChange={(e) => setArtForm({ ...artForm, lead_time_days: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <textarea
                rows={2}
                placeholder="Design inspiration & finish details..."
                value={artForm.description}
                onChange={(e) => setArtForm({ ...artForm, description: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-stone-300 px-3 py-2 text-xs text-stone-600">
                <ImagePlus className="h-4 w-4 text-amber-700" />
                <span>{artImage ? artImage.name : "Upload international design photo..."}</span>
                <input
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={(e) => setArtImage(e.target.files?.[0] || null)}
                />
              </label>
              <button
                type="submit"
                className="w-full rounded-lg bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800"
              >
                Publish Design Art
              </button>
            </form>

            <div className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
              <h3 className="text-lg font-bold">Published International Design Arts</h3>
              <div className="space-y-2.5 max-h-96 overflow-y-auto">
                {designArts.map((a) => (
                  <div key={a.id} className="flex items-center justify-between gap-3 rounded-xl border border-stone-200 p-3">
                    <div className="flex items-center gap-3">
                      {a.image && <img src={resolveMediaUrl(a.image)} alt={a.title} className="h-12 w-12 rounded-lg object-cover" />}
                      <div>
                        <div className="font-bold text-stone-900">{a.title}</div>
                        <div className="text-xs text-stone-500">
                          {a.origin_country} · {a.estimated_price ? formatETB(a.estimated_price) : "On Request"}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
            <h3 className="text-lg font-bold">Customer Design Art Bookings (Review &amp; Accept)</h3>
            {artBookings.map((b) => (
              <div key={b.id} className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-stone-200 p-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-bold">{b.booking_number}</span>
                    <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-900">
                      {b.status}
                    </span>
                  </div>
                  <div className="text-sm font-medium text-stone-800">
                    {b.art_title} ({b.origin_country}) · Qty {b.quantity}
                  </div>
                  <div className="text-xs text-stone-500">
                    Customer: {b.customer_name} ({b.contact_phone}) · Color: {b.preferred_color || "N/A"} · Material: {b.preferred_material || "N/A"}
                  </div>
                  {b.dimensions_notes && <div className="text-xs text-stone-500">Dimensions: {b.dimensions_notes}</div>}
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {b.status === "PENDING" && (
                    <>
                      <input
                        type="number"
                        step="0.01"
                        placeholder="Agreed Price (ETB)"
                        value={artAgreePrices[b.id] || ""}
                        onChange={(e) => setArtAgreePrices({ ...artAgreePrices, [b.id]: e.target.value })}
                        className="w-36 rounded-lg border border-stone-300 px-2.5 py-1.5 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => acceptArtBooking(b.id)}
                        className="inline-flex items-center gap-1 rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
                      >
                        <Check className="h-3.5 w-3.5" /> Accept Booking
                      </button>
                      <button
                        type="button"
                        onClick={() => rejectArtBooking(b.id)}
                        className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                      >
                        <X className="h-3.5 w-3.5" /> Reject
                      </button>
                    </>
                  )}
                  {b.status === "ACCEPTED" && (
                    <button
                      type="button"
                      onClick={() => updateArtBookingStatus(b.id, "IN_PROGRESS")}
                      className="rounded-lg bg-amber-700 px-3 py-1.5 text-xs font-semibold text-white"
                    >
                      Start Build
                    </button>
                  )}
                  {b.status === "IN_PROGRESS" && (
                    <button
                      type="button"
                      onClick={() => updateArtBookingStatus(b.id, "COMPLETED")}
                      className="rounded-lg bg-stone-900 px-3 py-1.5 text-xs font-semibold text-white"
                    >
                      Mark Completed
                    </button>
                  )}
                </div>
              </div>
            ))}
            {!artBookings.length && <p className="text-sm text-stone-500">No design art bookings yet.</p>}
          </div>
        </div>
      )}

      {tab === "designs" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <form onSubmit={createCustomDesign} className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
            <h3 className="text-lg font-bold">Publish Custom Design Inspiration</h3>
            <input
              required
              placeholder="Design Name (e.g., L-Shaped Velvet Sectional)"
              value={designForm.name}
              onChange={(e) => setDesignForm({ ...designForm, name: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <select
              required
              value={designForm.category}
              onChange={(e) => setDesignForm({ ...designForm, category: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            >
              <option value="">Select Category...</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.display_name || c.name}
                </option>
              ))}
            </select>
            <textarea
              rows={3}
              placeholder="Design inspiration details..."
              value={designForm.description}
              onChange={(e) => setDesignForm({ ...designForm, description: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <input
              type="url"
              placeholder="Optional Reference URL (Pinterest/External)"
              value={designForm.reference_url}
              onChange={(e) => setDesignForm({ ...designForm, reference_url: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-stone-300 px-3 py-2 text-xs text-stone-600">
              <ImagePlus className="h-4 w-4 text-amber-700" />
              <span>{designImage ? designImage.name : "Upload cover inspiration photo..."}</span>
              <input
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(e) => setDesignImage(e.target.files?.[0] || null)}
              />
            </label>
            <button
              type="submit"
              className="w-full rounded-lg bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800"
            >
              Publish Design
            </button>
          </form>

          <div className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
            <h3 className="text-lg font-bold">Published Custom Gallery Designs</h3>
            {customDesigns.map((d) => (
              <div key={d.id} className="flex items-center gap-3 rounded-xl border border-stone-200 p-3">
                {d.cover_image && (
                  <img src={resolveMediaUrl(d.cover_image)} alt={d.name} className="h-14 w-14 rounded-lg object-cover" />
                )}
                <div>
                  <div className="font-bold text-stone-900">{d.name}</div>
                  <div className="text-xs text-stone-500">{d.category_name}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "inventory" && <AdminInventoryPanel onNotice={setNotice} onError={setErrorMsg} />}

      {tab === "finance" && report && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {[
              { label: "Total Revenue", val: report.summary.total_revenue },
              { label: "COGS", val: report.summary.total_cogs },
              { label: "Gross Profit", val: report.summary.gross_profit },
              { label: "Operating Expenses", val: report.summary.total_operating_expenses },
              { label: "Operating Profit", val: report.summary.operating_profit },
            ].map((kpi) => (
              <div key={kpi.label} className="rounded-xl border border-stone-200 bg-white p-4">
                <div className="text-xs font-semibold uppercase text-stone-500">{kpi.label}</div>
                <div className="mt-1 text-lg font-bold text-stone-900">{formatETB(kpi.val)}</div>
              </div>
            ))}
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-bold text-stone-900">Product Profitability &amp; Overhead Allocation</h3>
              <a
                href={`${import.meta.env.VITE_API_BASE_URL || "/api"}/finance/reports/export/`}
                className="inline-flex items-center gap-1.5 rounded-lg bg-stone-900 px-3 py-1.5 text-xs font-semibold text-white"
              >
                <Download className="h-3.5 w-3.5" /> Export Excel
              </a>
            </div>
            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-stone-200 text-xs uppercase text-stone-500">
                  <tr>
                    <th className="py-2">Product</th>
                    <th className="py-2">Units</th>
                    <th className="py-2">Revenue</th>
                    <th className="py-2">Gross Profit</th>
                    <th className="py-2">Share %</th>
                    <th className="py-2">Allocated Overhead</th>
                    <th className="py-2">Net Contribution</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-stone-100">
                  {report.product_profitability.map((row) => (
                    <tr key={row.product_id}>
                      <td className="py-2.5 font-medium">{row.product_name}</td>
                      <td className="py-2.5">{row.units_sold}</td>
                      <td className="py-2.5">{formatETB(row.revenue)}</td>
                      <td className="py-2.5">{formatETB(row.gross_profit)}</td>
                      <td className="py-2.5">{row.revenue_share_pct}%</td>
                      <td className="py-2.5">{formatETB(row.allocated_overhead)}</td>
                      <td className="py-2.5 font-bold">{formatETB(row.net_contribution)}</td>
                    </tr>
                  ))}
                  {!report.product_profitability.length && (
                    <tr>
                      <td colSpan={7} className="py-6 text-center text-stone-500">
                        No completed sales in the selected period yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === "custom" && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Step 1-2: Admin receives request -> Admin contacts customer */}
            <div className="rounded-2xl border border-stone-200 bg-white p-6 space-y-4">
              <h3 className="text-lg font-bold">1. Custom Booking Requests (Receive &amp; Contact Customer)</h3>
              {customRequests.map((req) => (
                <div key={req.id} className="rounded-xl border border-stone-200 p-4 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-stone-900">{req.request_number}</span>
                    <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-900">
                      {req.status}
                    </span>
                  </div>
                  <p className="text-sm text-stone-700">{req.description}</p>
                  <div className="text-xs text-stone-500 space-y-0.5">
                    <div>
                      <strong>Customer:</strong> {req.customer_name} ({req.contact_phone} via {req.preferred_contact_method})
                    </div>
                    <div>
                      <strong>Specs:</strong> Qty {req.quantity} · Material: {req.preferred_material || "N/A"} · Color: {req.preferred_color || "N/A"}
                      {(req.width || req.height || req.depth) &&
                        ` · Dimensions (W×H×D): ${req.width || "—"}×${req.height || "—"}×${req.depth || "—"} cm`}
                    </div>
                    {req.selected_design_name && (
                      <div>
                        <strong>Selected Inspiration:</strong> {req.selected_design_name}
                      </div>
                    )}
                  </div>
                  {(req.images || []).length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {req.images.map((img) => {
                        const imgUrl = resolveMediaUrl(img.image);
                        return (
                          <a key={img.id} href={imgUrl} target="_blank" rel="noreferrer">
                            <img src={imgUrl} alt="Reference" className="h-14 w-14 rounded-lg object-cover border" />
                          </a>
                        );
                      })}
                    </div>
                  )}
                  {(req.quotations || []).length > 0 && (
                    <div className="space-y-1 text-xs">
                      {req.quotations.map((q) => (
                        <div key={q.id} className="rounded bg-stone-50 px-2.5 py-1.5 border border-stone-200">
                          {q.quotation_number} — {formatETB(q.total_amount)} (Deposit: {formatETB(q.deposit_amount)}) · <strong>{q.status}</strong>
                        </div>
                      ))}
                    </div>
                  )}
                  {req.status === "SUBMITTED" && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      <input
                        placeholder="Contact notes (phone call summary)..."
                        value={contactNotes[req.id] || ""}
                        onChange={(e) => setContactNotes({ ...contactNotes, [req.id]: e.target.value })}
                        className="flex-1 rounded-lg border border-stone-300 px-2.5 py-1 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => markCustomerContacted(req.id)}
                        className="inline-flex items-center gap-1 rounded-lg bg-stone-900 px-3 py-1 text-xs font-semibold text-white hover:bg-stone-800"
                      >
                        <PhoneCall className="h-3.5 w-3.5" /> Mark Contacted
                      </button>
                    </div>
                  )}
                  {req.status !== "ACCEPTED" && (
                    <button
                      type="button"
                      onClick={() => setQuoteForm({ ...quoteForm, request: String(req.id) })}
                      className="text-xs font-semibold text-amber-700 hover:underline"
                    >
                      {req.quotations?.some((q) => q.status === "REJECTED" || q.status === "REVISED")
                        ? "Prepare Revised Quotation →"
                        : "Prepare Quotation for this Request →"}
                    </button>
                  )}
                </div>
              ))}
              {!customRequests.length && <p className="text-sm text-stone-500">No custom requests yet.</p>}
            </div>

            {/* Step 3: Admin prepares or revises quotation */}
            <form onSubmit={createAndSendQuotation} className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3 h-fit">
              <h3 className="text-lg font-bold">2. Prepare &amp; Send Quotation (or Revise)</h3>
              <p className="text-xs text-stone-500">
                Contact the customer first, then enter material, labor, other, and delivery costs. If the customer requests a revision or rejects, prepare a new revised quotation here.
              </p>
              <select
                required
                value={quoteForm.request}
                onChange={(e) => setQuoteForm({ ...quoteForm, request: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              >
                <option value="">Select Custom Request...</option>
                {customRequests
                  .filter((r) => r.status !== "ACCEPTED")
                  .map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.request_number} — {r.customer_name} ({r.status})
                    </option>
                  ))}
              </select>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Material Cost (ETB)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={quoteForm.material_cost}
                    onChange={(e) => updateQuoteCostField("material_cost", e.target.value)}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Labor Cost (ETB)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={quoteForm.labor_cost}
                    onChange={(e) => updateQuoteCostField("labor_cost", e.target.value)}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Other Cost (ETB)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={quoteForm.other_cost}
                    onChange={(e) => updateQuoteCostField("other_cost", e.target.value)}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Delivery Cost (ETB)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={quoteForm.delivery_cost}
                    onChange={(e) => updateQuoteCostField("delivery_cost", e.target.value)}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Total Quote (ETB)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={quoteForm.total_amount}
                    onChange={(e) => setQuoteForm({ ...quoteForm, total_amount: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm font-bold"
                  />
                </div>
                <div>
                  <label className="text-[11px] font-semibold uppercase text-stone-500">Agreed Deposit (ETB)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={quoteForm.deposit_amount}
                    onChange={(e) => setQuoteForm({ ...quoteForm, deposit_amount: e.target.value })}
                    className="mt-0.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <div>
                <label className="text-[11px] font-semibold uppercase text-stone-500">Valid Until</label>
                <input
                  type="date"
                  value={quoteForm.valid_until}
                  onChange={(e) => setQuoteForm({ ...quoteForm, valid_until: e.target.value })}
                  className="mt-0.5 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
              </div>
              <textarea
                rows={2}
                placeholder="Notes for customer (lead time, materials, delivery terms)..."
                value={quoteForm.admin_notes}
                onChange={(e) => setQuoteForm({ ...quoteForm, admin_notes: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800"
              >
                Create &amp; Send Quotation to Customer
              </button>
            </form>
          </div>

          {/* Step 4: Confirmed Custom Orders -> Deposit -> Production -> Balance & Delivery */}
          <div className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
            <h3 className="flex items-center gap-2 text-lg font-bold">
              <CheckCircle2 className="h-5 w-5 text-emerald-700" /> 3. Confirmed Custom Orders (Deposit → Production → Balance &amp; Delivery)
            </h3>
            <div className="space-y-3">
              {customOrders.map((co) => {
                const action = PRODUCTION_NEXT[co.production_status];
                return (
                  <div key={co.id} className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-stone-200 p-4">
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="font-bold text-stone-900">{co.order_number}</span>
                        <span className="rounded-full bg-stone-100 px-2.5 py-0.5 text-xs font-semibold text-stone-800">
                          {co.production_status}
                        </span>
                        <span className="text-xs text-stone-500">Delivery: {co.delivery_status}</span>
                      </div>
                      <div className="text-xs text-stone-600">
                        Customer: {co.customer_name || co.customer_email} · Qty {co.quantity} · {co.preferred_material}
                        {(co.width || co.height || co.depth) && ` · ${co.width || "—"}×${co.height || "—"}×${co.depth || "—"} cm`}
                      </div>
                      <div className="text-xs font-medium text-stone-700">
                        Total: {formatETB(co.total_amount)} · Deposit Req: {formatETB(co.deposit_required)} · Paid: {formatETB(co.deposit_paid)} · Balance Due: {formatETB(co.balance_due)}
                      </div>
                    </div>
                    {action && (
                      <button
                        type="button"
                        onClick={() => advanceCustomOrderStatus(co.id, action.next)}
                        className="rounded-lg bg-amber-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-amber-800"
                      >
                        {action.label}
                      </button>
                    )}
                  </div>
                );
              })}
              {!customOrders.length && (
                <p className="text-sm text-stone-500">
                  No confirmed custom orders yet (orders appear here after a customer accepts a quotation).
                </p>
              )}
            </div>
          </div>
        </div>
      )}

      {tab === "expenses" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
            <h3 className="text-lg font-bold">Expenses &amp; Recurring Rent</h3>
            {expenses.map((exp) => (
              <div key={exp.id} className="flex items-center justify-between rounded-xl border border-stone-200 p-3">
                <div>
                  <div className="font-semibold text-stone-900">{exp.category_name}</div>
                  <div className="text-xs text-stone-500">
                    {exp.description} · {exp.frequency}
                  </div>
                </div>
                <div className="font-bold">{formatETB(exp.amount)}</div>
              </div>
            ))}
          </div>

          <form onSubmit={createExpense} className="rounded-2xl border border-stone-200 bg-white p-6 space-y-3">
            <h3 className="flex items-center gap-1.5 text-lg font-bold">
              <PlusCircle className="h-4 w-4" /> Add Operating Expense / Rent
            </h3>
            <select
              required
              value={newExpense.category}
              onChange={(e) => setNewExpense({ ...newExpense, category: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            >
              <option value="">Select Expense Category...</option>
              {expenseCats.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <input
              required
              placeholder="Description (e.g. Showroom Rent)"
              value={newExpense.description}
              onChange={(e) => setNewExpense({ ...newExpense, description: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <div className="grid grid-cols-2 gap-3">
              <input
                required
                type="number"
                placeholder="Amount (ETB)"
                value={newExpense.amount}
                onChange={(e) => setNewExpense({ ...newExpense, amount: e.target.value })}
                className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <select
                value={newExpense.frequency}
                onChange={(e) => setNewExpense({ ...newExpense, frequency: e.target.value })}
                className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
              >
                <option value="MONTHLY">Monthly (Recurring)</option>
                <option value="ONE_TIME">One-Time</option>
                <option value="YEARLY">Yearly</option>
              </select>
            </div>
            <button
              type="submit"
              className="w-full rounded-lg bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800"
            >
              Save Expense
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
