import React, { useEffect, useMemo, useState } from "react";
import { CheckCircle2, Clock, Globe2, Palette, Send, Sparkles, X } from "lucide-react";
import api, { formatETB, resolveMediaUrl } from "../api/client";

export default function SelectArtsPage({ user, onRequireAuth }) {
  const [arts, setArts] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [countryFilter, setCountryFilter] = useState("ALL");
  const [activeArt, setActiveArt] = useState(null);
  const [form, setForm] = useState({
    contact_phone: user?.phone || "",
    preferred_color: "",
    preferred_material: "Solid Hardwood & Premium Fabric",
    dimensions_notes: "",
    quantity: 1,
    notes: "",
  });
  const [feedback, setFeedback] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const loadArtsAndBookings = async () => {
    const artRes = await api.get("/custom-furniture/arts/");
    setArts(artRes.data.results || artRes.data || []);
    if (user) {
      try {
        const bRes = await api.get("/custom-furniture/art-bookings/");
        setBookings(bRes.data.results || bRes.data || []);
      } catch {
        setBookings([]);
      }
    } else {
      setBookings([]);
    }
  };

  useEffect(() => {
    loadArtsAndBookings();
  }, [user]);

  const countries = useMemo(() => {
    const set = new Set(arts.map((a) => a.origin_country).filter(Boolean));
    return ["ALL", ...Array.from(set)];
  }, [arts]);

  const visibleArts = useMemo(() => {
    if (countryFilter === "ALL") return arts;
    return arts.filter((a) => a.origin_country === countryFilter);
  }, [arts, countryFilter]);

  const openBooking = (art) => {
    if (!user) {
      onRequireAuth?.();
      return;
    }
    setError("");
    setFeedback("");
    setActiveArt(art);
  };

  const submitArtBooking = async (e) => {
    e.preventDefault();
    if (!activeArt) return;
    setBusy(true);
    setError("");
    try {
      const res = await api.post("/custom-furniture/art-bookings/", {
        design_art: activeArt.id,
        ...form,
      });
      setFeedback(
        `Art booking ${res.data.booking_number} submitted for "${activeArt.title}"! ND Furniture Admin will review and accept your request.`
      );
      setActiveArt(null);
      setForm({
        contact_phone: user?.phone || "",
        preferred_color: "",
        preferred_material: "Solid Hardwood & Premium Fabric",
        dimensions_notes: "",
        quantity: 1,
        notes: "",
      });
      loadArtsAndBookings();
    } catch (err) {
      setError(err.response?.data?.detail || "Could not submit art booking.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Aesthetic International Design Arts Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-stone-900 via-stone-800 to-amber-950 p-8 text-white shadow-lg">
        <div className="max-w-2xl space-y-3">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/20 px-3 py-1 text-xs font-semibold text-amber-200">
            <Globe2 className="h-3.5 w-3.5" /> International Furniture Arts Collection
          </span>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Select Global Design Arts &amp; Book Your Build
          </h1>
          <p className="text-sm leading-relaxed text-stone-300">
            Explore curated furniture arts inspired by Italy, Turkey, Japan, and beyond. Pick an art
            card you love, submit your booking preferences, and ND Furniture Admin will review and
            accept your build.
          </p>
        </div>
      </div>

      {feedback && (
        <div className="rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-medium text-emerald-800">
          {feedback}
        </div>
      )}

      {/* Country Filter Pills */}
      <div className="flex flex-wrap items-center gap-2">
        {countries.map((country) => (
          <button
            key={country}
            type="button"
            onClick={() => setCountryFilter(country)}
            className={`rounded-full px-4 py-1.5 text-xs font-semibold transition ${
              countryFilter === country
                ? "bg-stone-900 text-white shadow-sm"
                : "border border-stone-200 bg-white text-stone-700 hover:border-amber-700"
            }`}
          >
            {country === "ALL" ? "All Countries" : country}
          </button>
        ))}
      </div>

      {/* Design Arts Image Cards */}
      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {visibleArts.map((art) => (
          <div
            key={art.id}
            className="group flex flex-col justify-between overflow-hidden rounded-2xl border border-stone-200/80 bg-white shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
          >
            <div>
              <div className="relative h-56 w-full overflow-hidden bg-gradient-to-br from-stone-100 to-amber-50">
                {art.image ? (
                  <img
                    src={resolveMediaUrl(art.image)}
                    alt={art.title}
                    className="h-full w-full object-cover transition duration-500 group-hover:scale-105"
                  />
                ) : (
                  <div className="flex h-full w-full flex-col items-center justify-center text-stone-400">
                    <Palette className="h-10 w-10 text-amber-700/60" />
                    <span className="mt-2 text-xs font-medium">{art.origin_country} Art Design</span>
                  </div>
                )}
                <span className="absolute left-3 top-3 inline-flex items-center gap-1 rounded-full bg-stone-900/85 px-3 py-1 text-[11px] font-semibold text-amber-200 backdrop-blur">
                  <Globe2 className="h-3 w-3" /> {art.origin_country}
                </span>
              </div>

              <div className="p-5 space-y-2">
                <div className="flex items-center justify-between text-xs font-semibold text-amber-800">
                  <span>{art.category_name || "Bespoke Art"}</span>
                  <span className="inline-flex items-center gap-1 text-stone-500">
                    <Clock className="h-3 w-3" /> ~{art.lead_time_days} days
                  </span>
                </div>
                <h3 className="text-lg font-bold text-stone-900">{art.title}</h3>
                <p className="line-clamp-2 text-sm text-stone-600">{art.description}</p>
              </div>
            </div>

            <div className="border-t border-stone-100 p-5 pt-3 flex items-center justify-between gap-3">
              <div>
                <div className="text-[11px] uppercase tracking-wide text-stone-400">Guide Price</div>
                <div className="text-sm font-bold text-stone-900">
                  {art.estimated_price ? formatETB(art.estimated_price) : "On Request"}
                </div>
              </div>
              <button
                type="button"
                onClick={() => openBooking(art)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-amber-700 px-4 py-2 text-xs font-semibold text-white transition hover:bg-amber-800"
              >
                <Sparkles className="h-3.5 w-3.5" /> Select &amp; Book
              </button>
            </div>
          </div>
        ))}
        {!visibleArts.length && (
          <div className="col-span-full rounded-2xl border border-stone-200 bg-white p-10 text-center text-sm text-stone-500">
            No international design arts published for this filter yet.
          </div>
        )}
      </div>

      {/* Customer's Art Bookings Status List */}
      {user && bookings.length > 0 && (
        <section className="rounded-2xl border border-stone-200 bg-white p-6 space-y-4">
          <h2 className="flex items-center gap-2 text-lg font-bold text-stone-900">
            <CheckCircle2 className="h-5 w-5 text-amber-700" /> My Selected Art Bookings
          </h2>
          <div className="grid gap-3 md:grid-cols-2">
            {bookings.map((b) => (
              <div key={b.id} className="flex items-center justify-between gap-3 rounded-xl border border-stone-200 p-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-stone-900">{b.booking_number}</span>
                    <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-900">
                      {b.status}
                    </span>
                  </div>
                  <div className="text-sm font-medium text-stone-700">
                    {b.art_title} ({b.origin_country}) · Qty {b.quantity}
                  </div>
                  {b.agreed_price && (
                    <div className="text-xs font-semibold text-emerald-700">
                      Agreed Price: {formatETB(b.agreed_price)}
                    </div>
                  )}
                  {b.admin_notes && <div className="text-xs text-stone-500">Admin note: {b.admin_notes}</div>}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Booking Modal */}
      {activeArt && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <form
            onSubmit={submitArtBooking}
            className="relative w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl space-y-3"
          >
            <button
              type="button"
              onClick={() => setActiveArt(null)}
              className="absolute right-4 top-4 text-stone-400 hover:text-stone-700"
            >
              <X className="h-5 w-5" />
            </button>
            <span className="inline-block rounded-full bg-amber-100 px-3 py-0.5 text-xs font-semibold text-amber-900">
              {activeArt.origin_country} · {activeArt.category_name || "Design Art"}
            </span>
            <h3 className="text-xl font-bold text-stone-900">Book: {activeArt.title}</h3>
            <div className="grid grid-cols-2 gap-3">
              <input
                required
                placeholder="Contact Phone (+251...)"
                value={form.contact_phone}
                onChange={(e) => setForm({ ...form, contact_phone: e.target.value })}
                className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <input
                type="number"
                min="1"
                required
                placeholder="Quantity"
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: Number(e.target.value) })}
                className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <input
                placeholder="Preferred Color"
                value={form.preferred_color}
                onChange={(e) => setForm({ ...form, preferred_color: e.target.value })}
                className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <input
                placeholder="Preferred Material"
                value={form.preferred_material}
                onChange={(e) => setForm({ ...form, preferred_material: e.target.value })}
                className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
            </div>
            <input
              placeholder="Dimensions (e.g., 260 x 95 x 85 cm)"
              value={form.dimensions_notes}
              onChange={(e) => setForm({ ...form, dimensions_notes: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            <textarea
              rows={2}
              placeholder="Additional customization notes..."
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
            {error && <p className="text-xs font-medium text-rose-600">{error}</p>}
            <button
              type="submit"
              disabled={busy}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              {busy ? "Submitting..." : "Submit Design Art Booking"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
