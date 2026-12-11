import React, { useEffect, useState } from "react";
import { Compass, Send, Upload } from "lucide-react";
import api from "../api/client";

export default function CustomGalleryPage({ user, categories, onRequireAuth }) {
  const [designs, setDesigns] = useState([]);
  const [selectedDesign, setSelectedDesign] = useState(null);
  const [form, setForm] = useState({
    furniture_type: "",
    description: "",
    preferred_material: "Solid Wanza / Oak",
    preferred_color: "Natural Walnut",
    width: "",
    height: "",
    depth: "",
    quantity: 1,
    customer_reference_url: "",
    contact_phone: user?.phone || "",
    preferred_contact_method: "PHONE",
  });
  const [files, setFiles] = useState([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [errorMsg, setErrorMsg] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.get("/custom-furniture/designs/").then((res) => {
      setDesigns(res.data.results || res.data || []);
    });
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!user) {
      onRequireAuth?.();
      return;
    }
    setSubmitting(true);
    setStatusMsg("");
    setErrorMsg("");
    try {
      const payload = {
        ...form,
        selected_design: selectedDesign?.id || null,
        furniture_type: form.furniture_type || selectedDesign?.category || null,
        width: form.width || null,
        height: form.height || null,
        depth: form.depth || null,
      };
      const res = await api.post("/custom-furniture/requests/", payload);
      const reqId = res.data.id;
      for (const file of files) {
        const fd = new FormData();
        fd.append("image", file);
        await api.post(`/custom-furniture/requests/${reqId}/images/`, fd, {
          headers: { "Content-Type": "multipart/form-data" },
        });
      }
      setStatusMsg(
        `Booking request ${res.data.request_number} submitted! Our team will contact you via ${form.preferred_contact_method} to discuss your quotation.`
      );
      setFiles([]);
    } catch (err) {
      setErrorMsg(err.response?.data?.detail || "Could not submit booking request.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="rounded-2xl bg-stone-900 p-8 text-white space-y-4">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/20 px-3 py-1 text-xs font-semibold text-amber-300">
          <Compass className="h-3.5 w-3.5" /> Type B · Custom Furniture Booking
        </span>
        <h2 className="text-3xl font-bold">Custom Design Gallery &amp; Quotation Request</h2>
        <p className="max-w-2xl text-sm text-stone-300">
          Browse design inspirations, upload your reference photos, and specify dimensions. It becomes
          a confirmed custom order only after our team contacts you and you accept the quotation.
        </p>
        <div className="flex flex-wrap gap-2 text-[11px] font-semibold text-amber-200">
          {[
            "1. Select Design & Upload Images",
            "2. Admin Contacts You",
            "3. Review Quotation",
            "4. Accept & Pay Deposit",
            "5. Production Begins",
            "6. Balance & Delivery",
          ].map((step) => (
            <span key={step} className="rounded-full bg-white/10 px-3 py-1">
              {step}
            </span>
          ))}
        </div>
      </div>

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {designs.map((design) => {
          const isSelected = selectedDesign?.id === design.id;
          return (
            <div
              key={design.id}
              className={`flex flex-col justify-between rounded-2xl border bg-white p-5 transition ${
                isSelected ? "border-amber-600 ring-2 ring-amber-600/20" : "border-stone-200"
              }`}
            >
              <div>
                {design.cover_image && (
                  <img
                    src={design.cover_image}
                    alt={design.name}
                    className="mb-3 h-44 w-full rounded-xl object-cover bg-stone-100"
                  />
                )}
                <span className="text-xs font-semibold uppercase tracking-wide text-amber-700">
                  {design.category_name}
                </span>
                <h3 className="mt-1 text-lg font-bold text-stone-900">{design.name}</h3>
                <p className="mt-2 text-sm text-stone-600">{design.description}</p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setSelectedDesign(design);
                  setForm((prev) => ({
                    ...prev,
                    furniture_type: design.category ? String(design.category) : prev.furniture_type,
                  }));
                }}
                className={`mt-4 w-full rounded-lg px-4 py-2 text-sm font-semibold transition ${
                  isSelected
                    ? "bg-amber-700 text-white"
                    : "bg-stone-100 text-stone-900 hover:bg-stone-200"
                }`}
              >
                {isSelected ? "Selected Inspiration" : "Select This Design"}
              </button>
            </div>
          );
        })}
      </div>

      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm space-y-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-xl font-bold text-stone-900">
            Submit Custom Booking Specifications
            {selectedDesign ? ` — ${selectedDesign.name}` : ""}
          </h3>
          {selectedDesign && (
            <button
              type="button"
              onClick={() => setSelectedDesign(null)}
              className="text-xs font-semibold text-stone-500 hover:text-stone-900"
            >
              Clear selection
            </button>
          )}
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <div>
            <label className="text-xs font-semibold text-stone-600">Furniture Type</label>
            <select
              value={form.furniture_type}
              onChange={(e) => setForm({ ...form, furniture_type: e.target.value })}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            >
              <option value="">Select category...</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.display_name || cat.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-stone-600">Preferred Material</label>
            <input
              type="text"
              value={form.preferred_material}
              onChange={(e) => setForm({ ...form, preferred_material: e.target.value })}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-stone-600">Preferred Color / Finish</label>
            <input
              type="text"
              value={form.preferred_color}
              onChange={(e) => setForm({ ...form, preferred_color: e.target.value })}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-4">
          <div>
            <label className="text-xs font-semibold text-stone-600">Width (cm)</label>
            <input
              type="number"
              step="0.01"
              value={form.width}
              onChange={(e) => setForm({ ...form, width: e.target.value })}
              placeholder="e.g. 240"
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-stone-600">Height (cm)</label>
            <input
              type="number"
              step="0.01"
              value={form.height}
              onChange={(e) => setForm({ ...form, height: e.target.value })}
              placeholder="e.g. 85"
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-stone-600">Depth (cm)</label>
            <input
              type="number"
              step="0.01"
              value={form.depth}
              onChange={(e) => setForm({ ...form, depth: e.target.value })}
              placeholder="e.g. 95"
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-stone-600">Quantity</label>
            <input
              type="number"
              min="1"
              required
              value={form.quantity}
              onChange={(e) => setForm({ ...form, quantity: Number(e.target.value) })}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div>
          <label className="text-xs font-semibold text-stone-600">Design Details &amp; Notes</label>
          <textarea
            required
            rows={3}
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Describe fabric, seating arrangement, storage compartments, or room constraints..."
            className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <div>
            <label className="text-xs font-semibold text-stone-600">Contact Phone</label>
            <input
              type="text"
              required
              value={form.contact_phone}
              onChange={(e) => setForm({ ...form, contact_phone: e.target.value })}
              placeholder="+2519..."
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-stone-600">Preferred Contact</label>
            <select
              value={form.preferred_contact_method}
              onChange={(e) => setForm({ ...form, preferred_contact_method: e.target.value })}
              className="mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
            >
              <option value="PHONE">Phone Call</option>
              <option value="WHATSAPP">WhatsApp</option>
              <option value="EMAIL">Email</option>
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-stone-600">Upload Reference Images</label>
            <label className="mt-1 flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-stone-300 px-3 py-2 text-sm text-stone-600 hover:bg-stone-50">
              <Upload className="h-4 w-4" />
              <span>{files.length ? `${files.length} file(s) selected` : "Choose images..."}</span>
              <input
                type="file"
                multiple
                accept="image/*"
                className="hidden"
                onChange={(e) => setFiles(Array.from(e.target.files || []))}
              />
            </label>
          </div>
        </div>

        {statusMsg && (
          <div className="rounded-lg bg-emerald-50 p-3 text-sm font-medium text-emerald-800">
            {statusMsg}
          </div>
        )}
        {errorMsg && (
          <div className="rounded-lg bg-rose-50 p-3 text-sm font-medium text-rose-700">
            {errorMsg}
          </div>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center gap-2 rounded-lg bg-stone-900 px-6 py-2.5 text-sm font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
          {submitting ? "Submitting..." : "Request Quotation"}
        </button>
      </form>
    </div>
  );
}
