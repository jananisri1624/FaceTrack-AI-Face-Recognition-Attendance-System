import React, { useEffect, useState } from "react";
import { Save, ShieldCheck } from "lucide-react";
import api from "../services/api";
import { SystemSettings } from "../types";

export const SettingsPage: React.FC = () => {
  const [settings, setSettings] = useState<SystemSettings | null>(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    api.get<SystemSettings>("/settings").then((r) => setSettings(r.data));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    setSaving(true);
    setMessage(null);
    try {
      const res = await api.put<SystemSettings>("/settings", {
        recognition_threshold: settings.recognition_threshold,
        low_confidence_margin: settings.low_confidence_margin,
        confirm_low_confidence: settings.confirm_low_confidence,
        liveness_enabled: settings.liveness_enabled,
        liveness_challenge_mode: settings.liveness_challenge_mode,
        late_threshold_minutes: settings.late_threshold_minutes,
        biometric_retention_days: settings.biometric_retention_days,
      });
      setSettings(res.data);
      setMessage("System settings saved and logged to audit trail.");
    } catch (err: any) {
      setMessage(err.response?.data?.detail || "Only administrators can update system settings.");
    } finally {
      setSaving(false);
    }
  };

  if (!settings) return <div className="text-slate-400 text-sm py-12 text-center">Loading settings...</div>;

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-2xl font-bold text-white tracking-tight">System &amp; Recognition Settings</h2>
        <p className="text-sm text-slate-400">
          Configure recognition thresholds, prototype liveness verification, and DPDP Act 2023 retention policies
        </p>
      </div>

      {message && (
        <div className="rounded-xl bg-blue-500/10 border border-blue-500/30 px-4 py-3 text-xs text-blue-300">
          {message}
        </div>
      )}

      <form onSubmit={handleSave} className="glass-card rounded-2xl p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
          <div>
            <label className="block text-xs text-slate-300 mb-1.5">
              Cosine Similarity Threshold ({settings.recognition_threshold})
            </label>
            <input
              type="range"
              min={0.35}
              max={0.9}
              step={0.01}
              value={settings.recognition_threshold}
              onChange={(e) =>
                setSettings({ ...settings, recognition_threshold: Number(e.target.value) })
              }
              className="w-full"
            />
            <p className="text-[11px] text-slate-400 mt-1">
              Higher values reduce false positives. Similarity is not a calibrated probability.
            </p>
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-1.5">
              Low-Confidence Margin ({settings.low_confidence_margin})
            </label>
            <input
              type="range"
              min={0.02}
              max={0.2}
              step={0.01}
              value={settings.low_confidence_margin}
              onChange={(e) =>
                setSettings({ ...settings, low_confidence_margin: Number(e.target.value) })
              }
              className="w-full"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs text-slate-300 mb-1.5">Liveness Challenge Mode</label>
            <select
              value={settings.liveness_challenge_mode}
              onChange={(e) =>
                setSettings({
                  ...settings,
                  liveness_challenge_mode: e.target.value as SystemSettings["liveness_challenge_mode"],
                })
              }
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
            >
              <option value="random">Randomized (Blink / Turn)</option>
              <option value="blink">Blink Only</option>
              <option value="turn_left">Turn Left</option>
              <option value="turn_right">Turn Right</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-1.5">Late Threshold (Minutes)</label>
            <input
              type="number"
              min={1}
              max={120}
              value={settings.late_threshold_minutes}
              onChange={(e) =>
                setSettings({ ...settings, late_threshold_minutes: Number(e.target.value) })
              }
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
            />
          </div>

          <div>
            <label className="block text-xs text-slate-300 mb-1.5">Biometric Retention (Days)</label>
            <input
              type="number"
              min={30}
              max={1825}
              value={settings.biometric_retention_days}
              onChange={(e) =>
                setSettings({ ...settings, biometric_retention_days: Number(e.target.value) })
              }
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
            />
          </div>
        </div>

        <div className="space-y-2.5 pt-2">
          <label className="flex items-center gap-2.5 text-xs text-slate-200 cursor-pointer">
            <input
              type="checkbox"
              checked={settings.confirm_low_confidence}
              onChange={(e) =>
                setSettings({ ...settings, confirm_low_confidence: e.target.checked })
              }
            />
            Require operator human confirmation for low-confidence matches
          </label>
          <label className="flex items-center gap-2.5 text-xs text-slate-200 cursor-pointer">
            <input
              type="checkbox"
              checked={settings.liveness_enabled}
              onChange={(e) => setSettings({ ...settings, liveness_enabled: e.target.checked })}
            />
            Enable prototype-level liveness verification during live recognition
          </label>
        </div>

        <button
          type="submit"
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-xl accent-gradient px-5 py-2.5 text-xs font-semibold text-white"
        >
          <Save className="h-4 w-4" />
          {saving ? "Saving..." : "Save Configuration"}
        </button>
      </form>

      <div className="glass-card rounded-2xl p-5 flex items-start gap-3 text-xs text-slate-300">
        <ShieldCheck className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
        <div className="space-y-1">
          <p className="font-semibold text-white">Privacy &amp; DPDP Act 2023 Governance</p>
          <p>
            Biometric embeddings are encrypted at rest with Fernet symmetric encryption and never exposed via
            public endpoints. Raw face photographs are not stored during enrollment or recognition.
          </p>
        </div>
      </div>
    </div>
  );
};
