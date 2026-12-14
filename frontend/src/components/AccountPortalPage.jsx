import React, { useEffect, useState } from "react";
import { Check, CreditCard, Package, RotateCcw, Trash2, X } from "lucide-react";
import api, { formatETB, resolveMediaUrl } from "../api/client";

const CUSTOM_STEPS = [
  { key: "QUOTATION_ACCEPTED", label: "Order Created" },
  { key: "DEPOSIT_PAID", label: "Deposit Paid" },
  { key: "IN_PRODUCTION", label: "In Production" },
  { key: "QUALITY_CHECK", label: "Quality Check" },
  { key: "READY", label: "Ready" },
  { key: "DELIVERED", label: "Delivered" },
];

export default function AccountPortalPage({ user, cart, refreshCart }) {
  const [orders, setOrders] = useState([]);
  const [payments, setPayments] = useState([]);
  const [customRequests, setCustomRequests] = useState([]);
  const [customOrders, setCustomOrders] = useState([]);
  const [artBookings, setArtBookings] = useState([]);
  const [revisionNotes, setRevisionNotes] = useState({});
  const [address, setAddress] = useState({
    recipient_name: user?.full_name || "",
    phone: user?.phone || "",
    city: "Addis Ababa",
    sub_city: "Bole",
    address_line: "",
  });
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");

  const loadData = async () => {
    try {
      const [ordRes, reqRes, coRes, payRes, artRes] = await Promise.all([
        api.get("/orders/list/"),
        api.get("/custom-furniture/requests/"),
        api.get("/custom-furniture/orders/"),
        api.get("/payments/list/"),
        api.get("/custom-furniture/art-bookings/"),
      ]);
      setOrders(ordRes.data.results || ordRes.data || []);
      setCustomRequests(reqRes.data.results || reqRes.data || []);
      setCustomOrders(coRes.data.results || coRes.data || []);
      setPayments(payRes.data.results || payRes.data || []);
      setArtBookings(artRes.data.results || artRes.data || []);
    } catch {
      // handled cleanly by UI
    }
  };

  useEffect(() => {
    if (user) {
      loadData();
      refreshCart();
    }
  }, [user]);

  const updateCartQty = async (itemId, newQty) => {
    setError("");
    try {
      await api.patch(`/cart/items/${itemId}/`, { quantity: newQty });
      refreshCart();
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to update quantity.");
    }
  };

  const removeCartItem = async (itemId) => {
    await api.delete(`/cart/items/${itemId}/`);
    refreshCart();
  };

  const handleCheckout = async (e) => {
    e.preventDefault();
    setError("");
    setFeedback("");
    try {
      const res = await api.post("/orders/checkout/", {
        delivery_address: address,
      });
      setFeedback(`Order ${res.data.order_number} created and stock reserved! Proceed to Chapa payment below.`);
      refreshCart();
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Checkout failed.");
    }
  };

  const initChapa = async (payload) => {
    setError("");
    setFeedback("");
    try {
      const res = await api.post("/payments/initialize/", payload);
      if (res.data.checkout_url) {
        window.open(res.data.checkout_url, "_blank", "noopener,noreferrer");
      }
      setFeedback(
        `Chapa payment initialized (${res.data.transaction_reference}). Complete checkout, then click Verify if needed.`
      );
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Chapa initialization failed (check CHAPA_SECRET_KEY).");
    }
  };

  const verifyChapa = async (txRef) => {
    setError("");
    setFeedback("");
    try {
      const res = await api.get(`/payments/verify/${txRef}/`);
      setFeedback(`Payment ${txRef} status: ${res.data.status}`);
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not verify Chapa transaction.");
    }
  };

  const acceptQuotation = async (qId) => {
    setError("");
    try {
      await api.post(`/custom-furniture/quotations/${qId}/accept/`, {
        delivery_address: address,
      });
      setFeedback("Quotation accepted! Your custom order is created and ready for deposit payment.");
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not accept quotation.");
    }
  };

  const requestRevision = async (qId) => {
    setError("");
    try {
      await api.post(`/custom-furniture/quotations/${qId}/request-revision/`, {
        notes: revisionNotes[qId] || "Please revise the quotation.",
      });
      setFeedback("Revision requested. The admin will prepare an updated quotation.");
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not request revision.");
    }
  };

  const rejectQuotation = async (qId) => {
    setError("");
    await api.post(`/custom-furniture/quotations/${qId}/reject/`);
    setFeedback("Quotation rejected.");
    loadData();
  };

  if (!user) {
    return (
      <div className="rounded-2xl border border-stone-200 bg-white p-10 text-center">
        <p className="text-stone-600">Sign in to manage your shopping cart, orders, and custom quotations.</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {feedback && <div className="rounded-xl bg-emerald-50 p-4 text-sm font-medium text-emerald-800">{feedback}</div>}
      {error && <div className="rounded-xl bg-rose-50 p-4 text-sm font-medium text-rose-700">{error}</div>}

      {/* Cart & Checkout */}
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <h2 className="text-xl font-bold text-stone-900">Shopping Cart &amp; Checkout</h2>
        {!cart?.items?.length ? (
          <p className="mt-3 text-sm text-stone-500">Your cart is empty.</p>
        ) : (
          <div className="mt-4 grid gap-6 lg:grid-cols-3">
            <div className="space-y-3 lg:col-span-2">
              {cart.items.map((item) => (
                <div key={item.id} className="flex items-center justify-between rounded-xl border border-stone-200 p-4">
                  <div>
                    <div className="font-semibold text-stone-900">{item.product_name}</div>
                    <div className="text-xs text-stone-500">
                      {item.variant_label || item.sku} · {formatETB(item.unit_price)} ({item.available_stock} available)
                    </div>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="flex items-center rounded-lg border border-stone-300">
                      <button
                        onClick={() => updateCartQty(item.id, Math.max(1, item.quantity - 1))}
                        className="px-2.5 py-1 text-sm"
                      >
                        −
                      </button>
                      <span className="px-2 text-sm font-semibold">{item.quantity}</span>
                      <button
                        onClick={() => updateCartQty(item.id, Math.min(item.available_stock, item.quantity + 1))}
                        className="px-2.5 py-1 text-sm"
                      >
                        +
                      </button>
                    </div>
                    <div className="w-28 text-right text-sm font-bold">{formatETB(item.line_subtotal)}</div>
                    <button onClick={() => removeCartItem(item.id)} className="text-stone-400 hover:text-rose-600">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <form onSubmit={handleCheckout} className="space-y-3 rounded-xl bg-stone-50 p-4">
              <div className="flex justify-between text-base font-bold">
                <span>Subtotal</span>
                <span>{formatETB(cart.subtotal)}</span>
              </div>
              <input
                required
                placeholder="Recipient Name"
                value={address.recipient_name}
                onChange={(e) => setAddress({ ...address, recipient_name: e.target.value })}
                className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="Phone"
                value={address.phone}
                onChange={(e) => setAddress({ ...address, phone: e.target.value })}
                className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="City & Sub-city"
                value={address.city}
                onChange={(e) => setAddress({ ...address, city: e.target.value })}
                className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
              />
              <input
                required
                placeholder="Street / House Address"
                value={address.address_line}
                onChange={(e) => setAddress({ ...address, address_line: e.target.value })}
                className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800"
              >
                Place Order &amp; Reserve Stock
              </button>
            </form>
          </div>
        )}
      </section>

      {/* Ready-made Orders */}
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <h2 className="flex items-center gap-2 text-xl font-bold text-stone-900">
          <Package className="h-5 w-5" /> My Ready-Made Orders
        </h2>
        <div className="mt-4 space-y-3">
          {orders.map((order) => (
            <div key={order.id} className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-stone-200 p-4">
              <div>
                <div className="font-bold text-stone-900">{order.order_number}</div>
                <div className="text-xs text-stone-500">
                  Order: {order.order_status} · Payment: {order.payment_status}
                </div>
              </div>
              <div className="flex items-center gap-3">
                <span className="font-bold">{formatETB(order.total_amount)}</span>
                {order.payment_status === "PENDING" && order.order_status !== "CANCELLED" && (
                  <button
                    onClick={() => initChapa({ ready_made_order_id: order.id })}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
                  >
                    <CreditCard className="h-3.5 w-3.5" /> Pay with Chapa
                  </button>
                )}
              </div>
            </div>
          ))}
          {!orders.length && <p className="text-sm text-stone-500">No ready-made orders yet.</p>}
        </div>
      </section>

      {/* Custom Requests & Quotations (Review -> Accept / Revise / Reject) */}
      <section className="rounded-2xl border border-stone-200 bg-white p-6">
        <h2 className="text-xl font-bold text-stone-900">My Custom Bookings &amp; Quotations</h2>
        <div className="mt-4 space-y-4">
          {customRequests.map((req) => (
            <div key={req.id} className="rounded-xl border border-stone-200 p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-bold text-stone-900">{req.request_number}</span>
                  <span className="ml-2 rounded-full bg-stone-100 px-2.5 py-0.5 text-xs font-semibold text-stone-700">
                    {req.status}
                  </span>
                </div>
                <span className="text-xs text-stone-500">
                  Qty: {req.quantity} · {req.preferred_material}
                  {(req.width || req.height || req.depth) &&
                    ` · ${req.width || "—"}×${req.height || "—"}×${req.depth || "—"} cm`}
                </span>
              </div>
              <p className="text-sm text-stone-600">{req.description}</p>
              {(req.images || []).length > 0 && (
                <div className="flex flex-wrap gap-2">
                  {req.images.map((img) => (
                    <img key={img.id} src={resolveMediaUrl(img.image)} alt="Uploaded reference" className="h-12 w-12 rounded-lg object-cover border" />
                  ))}
                </div>
              )}

              {(req.quotations || []).map((q) => (
                <div key={q.id} className="rounded-lg bg-amber-50 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="font-semibold text-stone-900">
                      Quotation {q.quotation_number} ({q.status})
                    </div>
                    <div className="text-xs text-stone-600">Valid until {q.valid_until}</div>
                  </div>
                  <div className="grid grid-cols-2 gap-2 text-xs text-stone-700 sm:grid-cols-4">
                    <div>Material: {formatETB(q.material_cost)}</div>
                    <div>Labor: {formatETB(q.labor_cost)}</div>
                    <div>Other: {formatETB(q.other_cost)}</div>
                    <div>Delivery: {formatETB(q.delivery_cost)}</div>
                    <div className="font-bold">Total: {formatETB(q.total_amount)}</div>
                    <div className="font-semibold text-emerald-800">Deposit: {formatETB(q.deposit_amount)}</div>
                    <div>Balance: {formatETB(q.balance_amount)}</div>
                  </div>
                  {q.admin_notes && <p className="text-xs text-stone-600">Notes: {q.admin_notes}</p>}

                  {q.status === "SENT" && (
                    <div className="space-y-2 border-t border-amber-200 pt-2">
                      <div className="flex flex-wrap gap-2">
                        <button
                          onClick={() => acceptQuotation(q.id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
                        >
                          <Check className="h-3.5 w-3.5" /> Accept Quotation
                        </button>
                        <button
                          onClick={() => rejectQuotation(q.id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-rose-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                        >
                          <X className="h-3.5 w-3.5" /> Reject
                        </button>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <input
                          placeholder="Request changes (size, material, price)..."
                          value={revisionNotes[q.id] || ""}
                          onChange={(e) => setRevisionNotes({ ...revisionNotes, [q.id]: e.target.value })}
                          className="flex-1 rounded-lg border border-amber-300 bg-white px-2.5 py-1 text-xs"
                        />
                        <button
                          onClick={() => requestRevision(q.id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-amber-700 px-3 py-1 text-xs font-semibold text-white hover:bg-amber-800"
                        >
                          <RotateCcw className="h-3.5 w-3.5" /> Request Revision
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ))}
          {!customRequests.length && <p className="text-sm text-stone-500">No custom requests submitted yet.</p>}
        </div>

        {customOrders.length > 0 && (
          <div className="mt-6 border-t border-stone-200 pt-4 space-y-4">
            <h3 className="text-base font-bold text-stone-900">Confirmed Custom Orders</h3>
            {customOrders.map((co) => {
              const activeIdx = CUSTOM_STEPS.findIndex((s) => s.key === co.production_status);
              return (
                <div key={co.id} className="rounded-xl border border-stone-200 p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="font-bold">{co.order_number}</div>
                      <div className="text-xs text-stone-500">
                        Paid: {formatETB(co.deposit_paid)} · Balance Due: {formatETB(co.balance_due)}
                        {co.delivery_tracking_reference && ` · Tracking: ${co.delivery_tracking_reference}`}
                      </div>
                    </div>
                    {Number(co.balance_due) > 0 && (
                      <button
                        onClick={() =>
                          initChapa({
                            custom_order_id: co.id,
                            payment_type:
                              Number(co.deposit_paid) < Number(co.deposit_required) ? "DEPOSIT" : "BALANCE",
                          })
                        }
                        className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        <CreditCard className="h-3.5 w-3.5" />
                        {Number(co.deposit_paid) < Number(co.deposit_required)
                          ? `Pay Deposit (${formatETB(co.deposit_required)})`
                          : `Pay Balance (${formatETB(co.balance_due)})`}
                      </button>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {CUSTOM_STEPS.map((step, idx) => (
                      <span
                        key={step.key}
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                          idx <= activeIdx
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-stone-100 text-stone-400"
                        }`}
                      >
                        {idx + 1}. {step.label}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {artBookings.length > 0 && (
        <section className="rounded-2xl border border-stone-200 bg-white p-6">
          <h2 className="text-xl font-bold text-stone-900">My International Design Art Bookings</h2>
          <div className="mt-4 space-y-3">
            {artBookings.map((b) => (
              <div key={b.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-stone-200 p-4">
                <div>
                  <div className="font-bold text-stone-900">
                    {b.booking_number} · {b.art_title} ({b.origin_country})
                  </div>
                  <div className="text-xs text-stone-500">
                    Status: <strong>{b.status}</strong> · Qty {b.quantity}
                    {b.agreed_price && ` · Agreed Price: ${formatETB(b.agreed_price)}`}
                  </div>
                  {b.admin_notes && <div className="text-xs text-stone-600">{b.admin_notes}</div>}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {payments.length > 0 && (
        <section className="rounded-2xl border border-stone-200 bg-white p-6">
          <h2 className="text-xl font-bold text-stone-900">Recent Chapa Transactions</h2>
          <div className="mt-4 space-y-2">
            {payments.map((pay) => (
              <div key={pay.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-stone-200 p-3 text-sm">
                <div>
                  <span className="font-mono text-xs font-semibold">{pay.transaction_reference}</span>
                  <span className="ml-2 text-xs text-stone-500">
                    {pay.payment_type} · {pay.status}
                  </span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-bold">{formatETB(pay.amount)}</span>
                  {pay.status === "PENDING" && (
                    <button
                      onClick={() => verifyChapa(pay.transaction_reference)}
                      className="rounded-lg bg-stone-900 px-3 py-1 text-xs font-semibold text-white hover:bg-stone-800"
                    >
                      Verify Status
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
