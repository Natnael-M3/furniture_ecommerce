import React, { useState } from "react";
import { Eye, EyeOff, X } from "lucide-react";
import api from "../api/client";

function extractErrorMessage(err) {
  const data = err?.response?.data;
  if (!data) return "Authentication failed. Please check your connection and try again.";
  if (typeof data.detail === "string") return data.detail;
  if (typeof data === "string") return data;
  const parts = [];
  for (const [field, msgs] of Object.entries(data)) {
    if (Array.isArray(msgs)) {
      parts.push(`${field}: ${msgs.join(" ")}`);
    } else if (typeof msgs === "string") {
      parts.push(`${field}: ${msgs}`);
    }
  }
  return parts.length ? parts.join(" | ") : "Authentication failed.";
}

export default function AuthModal({ onClose, onSuccess, initialMode = "login" }) {
  const [mode, setMode] = useState(initialMode);
  const [form, setForm] = useState({ email: "", password: "", full_name: "", phone: "" });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const normalizedEmail = form.email.trim().toLowerCase();
      let res;
      if (mode === "register") {
        res = await api.post("/auth/register/", {
          email: normalizedEmail,
          full_name: form.full_name.trim(),
          phone: form.phone.trim(),
          password: form.password,
        });
        if (!res.data?.access) {
          res = await api.post("/auth/login/", {
            email: normalizedEmail,
            password: form.password,
          });
        }
      } else {
        res = await api.post("/auth/login/", {
          email: normalizedEmail,
          password: form.password,
        });
      }
      localStorage.setItem("access_token", res.data.access);
      localStorage.setItem("refresh_token", res.data.refresh);
      onSuccess(res.data.user);
      onClose();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="relative w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
        <button onClick={onClose} className="absolute right-4 top-4 text-stone-400 hover:text-stone-700">
          <X className="h-5 w-5" />
        </button>
        <h2 className="text-xl font-bold text-stone-900">
          {mode === "login" ? "Sign In" : "Create Customer Account"}
        </h2>
        <p className="mt-1 text-xs text-stone-500">
          {mode === "login"
            ? "Sign in with your email and password (customers or admin)."
            : "Create a customer account to add furniture to cart and place orders."}
        </p>
        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          {mode === "register" && (
            <>
              <input
                required
                placeholder="Full Name"
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
              <input
                placeholder="Phone (+251...)"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
              />
            </>
          )}
          <input
            required
            type="email"
            placeholder="Email Address"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            className="w-full rounded-lg border border-stone-300 px-3 py-2 text-sm"
          />
          <div className="relative">
            <input
              required
              type={showPassword ? "text" : "password"}
              minLength={mode === "register" ? 8 : undefined}
              placeholder={mode === "register" ? "Password (min 8 characters)" : "Password"}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full rounded-lg border border-stone-300 px-3 py-2 pr-10 text-sm"
            />
            <button
              type="button"
              onClick={() => setShowPassword((s) => !s)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              className="absolute right-2.5 top-2.5 text-stone-400 hover:text-stone-700"
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
          {error && <p className="rounded-lg bg-rose-50 p-2.5 text-xs font-medium text-rose-700">{error}</p>}
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-lg bg-stone-900 py-2.5 text-sm font-semibold text-white hover:bg-stone-800 disabled:opacity-50"
          >
            {busy ? "Please wait..." : mode === "login" ? "Sign In" : "Sign Up & Sign In"}
          </button>
        </form>
        <div className="mt-4 text-center text-xs text-stone-500">
          {mode === "login" ? (
            <button
              type="button"
              onClick={() => {
                setError("");
                setMode("register");
              }}
              className="font-semibold text-amber-700 hover:underline"
            >
              New customer? Sign up to purchase
            </button>
          ) : (
            <button
              type="button"
              onClick={() => {
                setError("");
                setMode("login");
              }}
              className="font-semibold text-amber-700 hover:underline"
            >
              Already have an account? Sign in
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
