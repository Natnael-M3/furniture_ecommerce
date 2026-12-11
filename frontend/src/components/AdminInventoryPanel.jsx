import React, { useEffect, useState } from "react";
import { AlertTriangle, ArrowDownCircle, ArrowUpCircle, Boxes, History, Layers, PlusCircle } from "lucide-react";
import api, { formatETB } from "../api/client";

export default function AdminInventoryPanel({ onNotice, onError }) {
  const [subTab, setSubTab] = useState("finished");
  const [summary, setSummary] = useState(null);
  const [inventory, setInventory] = useState([]);
  const [materials, setMaterials] = useState([]);
  const [stockMovements, setStockMovements] = useState([]);
  const [materialMovements, setMaterialMovements] = useState([]);

  const [variantIn, setVariantIn] = useState({
    variant_id: "",
    quantity: "1",
    unit_cost: "",
    movement_type: "PRODUCTION",
    reference: "",
    notes: "",
  });
  const [variantOut, setVariantOut] = useState({
    variant_id: "",
    quantity: "1",
    movement_type: "ADJUSTMENT",
    reference: "",
    notes: "",
  });

  const [newMaterial, setNewMaterial] = useState({
    name: "",
    sku: "",
    unit: "pcs",
    quantity_on_hand: "0",
    reorder_level: "5",
    unit_cost: "0",
  });
  const [matIn, setMatIn] = useState({
    material_id: "",
    quantity: "1",
    unit_cost: "",
    reference: "",
    notes: "",
  });
  const [matOut, setMatOut] = useState({
    material_id: "",
    quantity: "1",
    movement_type: "STOCK_OUT",
    reference: "",
    notes: "",
  });

  const loadInventory = async () => {
    try {
      const [sumRes, invRes, matRes, smRes, mmRes] = await Promise.all([
        api.get("/inventory/stock/summary/"),
        api.get("/inventory/stock/"),
        api.get("/inventory/materials/"),
        api.get("/inventory/movements/"),
        api.get("/inventory/material-movements/"),
      ]);
      setSummary(sumRes.data);
      const invList = invRes.data.results || invRes.data || [];
      const matList = matRes.data.results || matRes.data || [];
      setInventory(invList);
      setMaterials(matList);
      setStockMovements(smRes.data.results || smRes.data || []);
      setMaterialMovements(mmRes.data.results || mmRes.data || []);
      if (invList.length && !variantIn.variant_id) {
        setVariantIn((p) => ({ ...p, variant_id: String(invList[0].variant) }));
        setVariantOut((p) => ({ ...p, variant_id: String(invList[0].variant) }));
      }
      if (matList.length && !matIn.material_id) {
        setMatIn((p) => ({ ...p, material_id: String(matList[0].id) }));
        setMatOut((p) => ({ ...p, material_id: String(matList[0].id) }));
      }
    } catch {
      // handled cleanly
    }
  };

  useEffect(() => {
    loadInventory();
  }, []);

  const handleVariantStockIn = async (e) => {
    e.preventDefault();
    onError("");
    try {
      await api.post("/inventory/stock/stock-in/", {
        ...variantIn,
        quantity: Number(variantIn.quantity),
      });
      onNotice("Finished goods Stock In recorded & weighted-average cost updated.");
      loadInventory();
    } catch (err) {
      onError(err.response?.data?.detail || "Could not record Stock In.");
    }
  };

  const handleVariantStockOut = async (e) => {
    e.preventDefault();
    onError("");
    try {
      await api.post("/inventory/stock/stock-out/", {
        ...variantOut,
        quantity: Number(variantOut.quantity),
      });
      onNotice("Finished goods Stock Out recorded.");
      loadInventory();
    } catch (err) {
      onError(err.response?.data?.detail || "Could not record Stock Out.");
    }
  };

  const handleCreateMaterial = async (e) => {
    e.preventDefault();
    onError("");
    try {
      await api.post("/inventory/materials/", newMaterial);
      setNewMaterial({ name: "", sku: "", unit: "pcs", quantity_on_hand: "0", reorder_level: "5", unit_cost: "0" });
      onNotice("Workshop raw material added.");
      loadInventory();
    } catch (err) {
      onError(JSON.stringify(err.response?.data || "Could not create raw material."));
    }
  };

  const handleMaterialStockIn = async (e) => {
    e.preventDefault();
    onError("");
    try {
      await api.post(`/inventory/materials/${matIn.material_id}/stock-in/`, {
        quantity: matIn.quantity,
        unit_cost: matIn.unit_cost,
        reference: matIn.reference,
        notes: matIn.notes,
      });
      onNotice("Material Stock In recorded & unit cost updated.");
      loadInventory();
    } catch (err) {
      onError(err.response?.data?.detail || "Could not record material Stock In.");
    }
  };

  const handleMaterialStockOut = async (e) => {
    e.preventDefault();
    onError("");
    try {
      await api.post(`/inventory/materials/${matOut.material_id}/stock-out/`, {
        quantity: matOut.quantity,
        movement_type: matOut.movement_type,
        reference: matOut.reference,
        notes: matOut.notes,
      });
      onNotice("Material Stock Out issued.");
      loadInventory();
    } catch (err) {
      onError(err.response?.data?.detail || "Could not issue material Stock Out.");
    }
  };

  return (
    <div className="space-y-6">
      {/* KPI Summary Cards */}
      {summary && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-stone-200 bg-white p-4">
            <div className="text-xs font-semibold uppercase text-stone-500">Finished Units On Hand</div>
            <div className="mt-1 text-2xl font-bold text-stone-900">
              {summary.finished_units_on_hand}{" "}
              <span className="text-xs font-medium text-stone-500">({summary.finished_units_reserved} reserved)</span>
            </div>
          </div>
          <div className="rounded-2xl border border-stone-200 bg-white p-4">
            <div className="text-xs font-semibold uppercase text-stone-500">Finished Stock Value</div>
            <div className="mt-1 text-2xl font-bold text-stone-900">{formatETB(summary.finished_stock_value)}</div>
          </div>
          <div className="rounded-2xl border border-stone-200 bg-white p-4">
            <div className="text-xs font-semibold uppercase text-stone-500">Raw Materials Value</div>
            <div className="mt-1 text-2xl font-bold text-stone-900">{formatETB(summary.raw_materials_value)}</div>
          </div>
          <div className="rounded-2xl border border-stone-200 bg-white p-4">
            <div className="text-xs font-semibold uppercase text-stone-500">Low-Stock Alerts</div>
            <div className="mt-1 flex items-center gap-2 text-2xl font-bold text-amber-700">
              <AlertTriangle className="h-5 w-5" />
              {summary.low_stock_variants + summary.low_stock_materials}
            </div>
          </div>
        </div>
      )}

      {/* Sub-tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: "finished", label: "Finished Goods (Stock In / Out)", icon: Boxes },
          { id: "materials", label: "Workshop Raw Materials (Stock In / Out)", icon: Layers },
          { id: "ledger", label: "Movement History Ledger", icon: History },
        ].map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setSubTab(t.id)}
              className={`inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold transition ${
                subTab === t.id
                  ? "bg-stone-900 text-white"
                  : "border border-stone-200 bg-white text-stone-700 hover:border-amber-700"
              }`}
            >
              <Icon className="h-3.5 w-3.5" /> {t.label}
            </button>
          );
        })}
      </div>

      {subTab === "finished" && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Variant Stock In */}
            <form onSubmit={handleVariantStockIn} className="rounded-2xl border border-emerald-200 bg-white p-6 space-y-3">
              <h3 className="flex items-center gap-2 text-base font-bold text-emerald-800">
                <ArrowDownCircle className="h-5 w-5" /> Stock In — Receive Finished Furniture
              </h3>
              <select
                required
                value={variantIn.variant_id}
                onChange={(e) => setVariantIn({ ...variantIn, variant_id: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              >
                <option value="">Select Variant SKU...</option>
                {inventory.map((inv) => (
                  <option key={inv.id} value={inv.variant}>
                    {inv.sku} — {inv.product_name} ({inv.variant_label})
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-3 gap-2">
                <input
                  required
                  type="number"
                  min="1"
                  placeholder="Quantity"
                  value={variantIn.quantity}
                  onChange={(e) => setVariantIn({ ...variantIn, quantity: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
                <input
                  required
                  type="number"
                  step="0.01"
                  min="0"
                  placeholder="Unit Cost (ETB)"
                  value={variantIn.unit_cost}
                  onChange={(e) => setVariantIn({ ...variantIn, unit_cost: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
                <select
                  value={variantIn.movement_type}
                  onChange={(e) => setVariantIn({ ...variantIn, movement_type: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                >
                  <option value="PRODUCTION">Workshop Production</option>
                  <option value="PURCHASE">Supplier Purchase</option>
                  <option value="RETURN">Customer Return</option>
                </select>
              </div>
              <input
                placeholder="Reference (e.g., PO-2026-01 or Batch #)"
                value={variantIn.reference}
                onChange={(e) => setVariantIn({ ...variantIn, reference: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-emerald-700 py-2 text-sm font-semibold text-white hover:bg-emerald-800"
              >
                Record Stock In
              </button>
            </form>

            {/* Variant Stock Out */}
            <form onSubmit={handleVariantStockOut} className="rounded-2xl border border-rose-200 bg-white p-6 space-y-3">
              <h3 className="flex items-center gap-2 text-base font-bold text-rose-700">
                <ArrowUpCircle className="h-5 w-5" /> Stock Out — Issue / Damage / Adjustment
              </h3>
              <select
                required
                value={variantOut.variant_id}
                onChange={(e) => setVariantOut({ ...variantOut, variant_id: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              >
                <option value="">Select Variant SKU...</option>
                {inventory.map((inv) => (
                  <option key={inv.id} value={inv.variant}>
                    {inv.sku} — {inv.product_name} ({inv.quantity_available} avail)
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-2">
                <input
                  required
                  type="number"
                  min="1"
                  placeholder="Quantity Out"
                  value={variantOut.quantity}
                  onChange={(e) => setVariantOut({ ...variantOut, quantity: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                />
                <select
                  value={variantOut.movement_type}
                  onChange={(e) => setVariantOut({ ...variantOut, movement_type: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-2 text-sm"
                >
                  <option value="ADJUSTMENT">Showroom / Manual Out</option>
                  <option value="DAMAGE">Damage Write-off</option>
                  <option value="SALE">Direct Offline Sale</option>
                </select>
              </div>
              <input
                placeholder="Reference / Reason"
                value={variantOut.reference}
                onChange={(e) => setVariantOut({ ...variantOut, reference: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-rose-700 py-2 text-sm font-semibold text-white hover:bg-rose-800"
              >
                Record Stock Out
              </button>
            </form>
          </div>

          {/* Live Finished Stock Table */}
          <div className="rounded-2xl border border-stone-200 bg-white p-6 overflow-x-auto">
            <h3 className="mb-3 text-lg font-bold text-stone-900">Finished Goods Inventory Levels</h3>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-stone-200 text-xs uppercase text-stone-500">
                <tr>
                  <th className="py-2">SKU</th>
                  <th className="py-2">Product</th>
                  <th className="py-2">On Hand</th>
                  <th className="py-2">Reserved</th>
                  <th className="py-2">Available</th>
                  <th className="py-2">Avg Cost</th>
                  <th className="py-2">Stock Value</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100">
                {inventory.map((inv) => (
                  <tr key={inv.id}>
                    <td className="py-2.5 font-mono text-xs">{inv.sku}</td>
                    <td className="py-2.5">{inv.product_name} ({inv.variant_label})</td>
                    <td className="py-2.5">{inv.quantity_on_hand}</td>
                    <td className="py-2.5">{inv.quantity_reserved}</td>
                    <td className="py-2.5 font-bold">{inv.quantity_available}</td>
                    <td className="py-2.5">{formatETB(inv.average_unit_cost)}</td>
                    <td className="py-2.5 font-semibold">{formatETB(inv.stock_value)}</td>
                    <td className="py-2.5">
                      {inv.is_low_stock ? (
                        <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-semibold text-rose-700">
                          Low Stock (≤{inv.reorder_level})
                        </span>
                      ) : (
                        <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                          Healthy
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {subTab === "materials" && (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-3">
            {/* Add New Raw Material */}
            <form onSubmit={handleCreateMaterial} className="rounded-2xl border border-stone-200 bg-white p-5 space-y-2.5">
              <h3 className="flex items-center gap-1.5 text-base font-bold">
                <PlusCircle className="h-4 w-4 text-amber-700" /> Add Material Item
              </h3>
              <input
                required
                placeholder="Material Name (e.g., Wanza Timber)"
                value={newMaterial.name}
                onChange={(e) => setNewMaterial({ ...newMaterial, name: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  required
                  placeholder="Material SKU"
                  value={newMaterial.sku}
                  onChange={(e) => setNewMaterial({ ...newMaterial, sku: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                />
                <select
                  value={newMaterial.unit}
                  onChange={(e) => setNewMaterial({ ...newMaterial, unit: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                >
                  <option value="pcs">pcs</option>
                  <option value="sqm">sqm</option>
                  <option value="meters">meters</option>
                  <option value="liters">liters</option>
                  <option value="kg">kg</option>
                </select>
              </div>
              <div className="grid grid-cols-3 gap-2">
                <input
                  type="number"
                  step="0.01"
                  placeholder="Qty"
                  value={newMaterial.quantity_on_hand}
                  onChange={(e) => setNewMaterial({ ...newMaterial, quantity_on_hand: e.target.value })}
                  className="rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
                />
                <input
                  type="number"
                  step="0.01"
                  placeholder="Reorder"
                  value={newMaterial.reorder_level}
                  onChange={(e) => setNewMaterial({ ...newMaterial, reorder_level: e.target.value })}
                  className="rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
                />
                <input
                  type="number"
                  step="0.01"
                  placeholder="Cost"
                  value={newMaterial.unit_cost}
                  onChange={(e) => setNewMaterial({ ...newMaterial, unit_cost: e.target.value })}
                  className="rounded-lg border border-stone-300 px-2.5 py-1.5 text-sm"
                />
              </div>
              <button
                type="submit"
                className="w-full rounded-lg bg-stone-900 py-2 text-xs font-semibold text-white hover:bg-stone-800"
              >
                Create Material
              </button>
            </form>

            {/* Material Stock In */}
            <form onSubmit={handleMaterialStockIn} className="rounded-2xl border border-emerald-200 bg-white p-5 space-y-2.5">
              <h3 className="flex items-center gap-1.5 text-base font-bold text-emerald-800">
                <ArrowDownCircle className="h-4 w-4" /> Material Stock In
              </h3>
              <select
                required
                value={matIn.material_id}
                onChange={(e) => setMatIn({ ...matIn, material_id: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
              >
                <option value="">Select Material...</option>
                {materials.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name} ({m.quantity_on_hand} {m.unit})
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-2">
                <input
                  required
                  type="number"
                  step="0.01"
                  min="0.01"
                  placeholder="Qty Received"
                  value={matIn.quantity}
                  onChange={(e) => setMatIn({ ...matIn, quantity: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                />
                <input
                  required
                  type="number"
                  step="0.01"
                  min="0"
                  placeholder="Unit Cost (ETB)"
                  value={matIn.unit_cost}
                  onChange={(e) => setMatIn({ ...matIn, unit_cost: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                />
              </div>
              <input
                placeholder="Supplier / Invoice Ref"
                value={matIn.reference}
                onChange={(e) => setMatIn({ ...matIn, reference: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-emerald-700 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
              >
                Receive Material
              </button>
            </form>

            {/* Material Stock Out */}
            <form onSubmit={handleMaterialStockOut} className="rounded-2xl border border-rose-200 bg-white p-5 space-y-2.5">
              <h3 className="flex items-center gap-1.5 text-base font-bold text-rose-700">
                <ArrowUpCircle className="h-4 w-4" /> Material Stock Out
              </h3>
              <select
                required
                value={matOut.material_id}
                onChange={(e) => setMatOut({ ...matOut, material_id: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
              >
                <option value="">Select Material...</option>
                {materials.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name} ({m.quantity_on_hand} {m.unit})
                  </option>
                ))}
              </select>
              <div className="grid grid-cols-2 gap-2">
                <input
                  required
                  type="number"
                  step="0.01"
                  min="0.01"
                  placeholder="Qty Issued"
                  value={matOut.quantity}
                  onChange={(e) => setMatOut({ ...matOut, quantity: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                />
                <select
                  value={matOut.movement_type}
                  onChange={(e) => setMatOut({ ...matOut, movement_type: e.target.value })}
                  className="rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
                >
                  <option value="STOCK_OUT">Workshop Issue</option>
                  <option value="DAMAGE">Damage / Scrap</option>
                  <option value="ADJUSTMENT">Audit Adjustment</option>
                </select>
              </div>
              <input
                placeholder="Job / Custom Order Ref"
                value={matOut.reference}
                onChange={(e) => setMatOut({ ...matOut, reference: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-1.5 text-sm"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-rose-700 py-2 text-xs font-semibold text-white hover:bg-rose-800"
              >
                Issue Material Out
              </button>
            </form>
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-6 overflow-x-auto">
            <h3 className="mb-3 text-lg font-bold text-stone-900">Workshop Raw Materials Stock</h3>
            <table className="w-full text-left text-sm">
              <thead className="border-b border-stone-200 text-xs uppercase text-stone-500">
                <tr>
                  <th className="py-2">SKU</th>
                  <th className="py-2">Material</th>
                  <th className="py-2">On Hand</th>
                  <th className="py-2">Unit Cost</th>
                  <th className="py-2">Total Value</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100">
                {materials.map((m) => (
                  <tr key={m.id}>
                    <td className="py-2.5 font-mono text-xs">{m.sku}</td>
                    <td className="py-2.5 font-medium">{m.name}</td>
                    <td className="py-2.5 font-bold">
                      {m.quantity_on_hand} {m.unit}
                    </td>
                    <td className="py-2.5">{formatETB(m.unit_cost)}</td>
                    <td className="py-2.5 font-semibold">{formatETB(m.stock_value)}</td>
                    <td className="py-2.5">
                      {m.is_low_stock ? (
                        <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-semibold text-rose-700">
                          Reorder (≤{m.reorder_level})
                        </span>
                      ) : (
                        <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                          In Stock
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {subTab === "ledger" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="rounded-2xl border border-stone-200 bg-white p-6">
            <h3 className="mb-3 text-base font-bold">Finished Goods Stock Movements</h3>
            <div className="space-y-2 max-h-96 overflow-y-auto text-xs">
              {stockMovements.map((m) => (
                <div key={m.id} className="flex items-center justify-between rounded-lg border border-stone-100 p-2.5">
                  <div>
                    <div className="font-semibold">
                      {m.sku} · {m.movement_type}
                    </div>
                    <div className="text-stone-500">{m.reference || "No ref"}</div>
                  </div>
                  <span className={`font-bold ${m.quantity >= 0 ? "text-emerald-700" : "text-rose-700"}`}>
                    {m.quantity >= 0 ? `+${m.quantity}` : m.quantity}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-stone-200 bg-white p-6">
            <h3 className="mb-3 text-base font-bold">Raw Material Stock Movements</h3>
            <div className="space-y-2 max-h-96 overflow-y-auto text-xs">
              {materialMovements.map((m) => (
                <div key={m.id} className="flex items-center justify-between rounded-lg border border-stone-100 p-2.5">
                  <div>
                    <div className="font-semibold">
                      {m.material_name} · {m.movement_type}
                    </div>
                    <div className="text-stone-500">{m.reference || "No ref"}</div>
                  </div>
                  <span className={`font-bold ${Number(m.quantity) >= 0 ? "text-emerald-700" : "text-rose-700"}`}>
                    {Number(m.quantity) >= 0 ? `+${m.quantity}` : m.quantity} {m.unit}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
