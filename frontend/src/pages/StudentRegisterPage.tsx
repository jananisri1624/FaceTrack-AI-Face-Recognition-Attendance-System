import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  Camera,
  CheckCircle2,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import api from "../services/api";
import { useWebcam } from "../hooks/useWebcam";
import { Department } from "../types";

export const StudentRegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const { videoRef, status: camStatus, error: camError, startCamera, stopCamera, captureFrameBase64 } =
    useWebcam();

  const [departments, setDepartments] = useState<Department[]>([]);
  const [form, setForm] = useState({
    full_name: "",
    student_id: "",
    email: "",
    department_id: "",
    course: "",
    year: 1,
    phone: "",
  });
  const [consentGiven, setConsentGiven] = useState(false);
  const [samples, setSamples] = useState<string[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    api.get<Department[]>("/departments").then((res) => {
      setDepartments(res.data);
      if (res.data.length > 0) {
        setForm((prev) => ({ ...prev, department_id: String(res.data[0].id) }));
      }
    });
  }, []);

  const captureSample = () => {
    if (samples.length >= 5) return;
    const frame = captureFrameBase64();
    if (frame) {
      setSamples((prev) => [...prev, frame]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    if (!consentGiven) {
      setError("Explicit informed consent under DPDP Act 2023 is required before biometric enrollment.");
      return;
    }
    if (samples.length < 3) {
      setError("Please capture at least 3 face samples from slightly different angles.");
      return;
    }

    setSubmitting(true);
    try {
      await api.post("/students", {
        ...form,
        department_id: Number(form.department_id),
        year: Number(form.year),
        phone: form.phone || null,
      });

      const enrollRes = await api.post("/face/register", {
        student_id: form.student_id,
        images: samples,
        consent_given: consentGiven,
      });

      stopCamera();
      setSuccess(enrollRes.data.message);
      setTimeout(() => navigate("/students"), 1800);
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      if (typeof detail === "string") {
        setError(detail);
      } else if (detail?.message) {
        setError(`${detail.message} ${(detail.rejection_reasons || []).join(" | ")}`);
      } else {
        setError("Registration failed. Please check inputs and face sample quality.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const anglePrompts = [
    "1. Look straight at the camera",
    "2. Slight left turn",
    "3. Slight right turn",
    "4. Slight chin up",
    "5. Natural smile / neutral",
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white tracking-tight">Student &amp; Biometric Registration</h2>
        <p className="text-sm text-slate-400">
          Enroll student profile and encrypted facial embeddings (raw images are never stored)
        </p>
      </div>

      {error && (
        <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 px-4 py-3 text-sm text-rose-300 flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/30 px-4 py-3 text-sm text-emerald-300 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{success}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Form Fields + DPDP Consent */}
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-white">1. Student Details</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Full Name *</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Student ID *</label>
              <input
                type="text"
                required
                value={form.student_id}
                onChange={(e) => setForm({ ...form, student_id: e.target.value })}
                placeholder="STU-2026-009"
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Email *</label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Phone (Optional)</label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Department *</label>
              <select
                value={form.department_id}
                onChange={(e) => setForm({ ...form, department_id: e.target.value })}
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-sm text-white"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Course *</label>
              <input
                type="text"
                required
                value={form.course}
                onChange={(e) => setForm({ ...form, course: e.target.value })}
                placeholder="B.Tech CSE"
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Year *</label>
              <input
                type="number"
                min={1}
                max={6}
                required
                value={form.year}
                onChange={(e) => setForm({ ...form, year: Number(e.target.value) })}
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
              />
            </div>
          </div>

          {/* DPDP Act 2023 Biometric Consent Notice */}
          <div className="rounded-xl bg-blue-500/10 border border-blue-500/25 p-4 space-y-2.5 text-xs">
            <div className="flex items-center gap-2 font-semibold text-blue-300">
              <ShieldCheck className="h-4 w-4" />
              <span>Informed Biometric Consent (DPDP Act, 2023)</span>
            </div>
            <p className="text-slate-300 leading-relaxed">
              <strong>Data Collected:</strong> Numerical facial feature embeddings only (no raw photographs are
              retained). <strong>Purpose:</strong> Automated attendance verification.{" "}
              <strong>Retention:</strong> Encrypted at rest with Fernet AES-128 for up to 365 days or until
              revoked. <strong>Rights:</strong> You may withdraw consent and delete your biometric template at
              any time via Student Management.
            </p>
            <label className="flex items-start gap-2.5 cursor-pointer pt-1">
              <input
                type="checkbox"
                checked={consentGiven}
                onChange={(e) => setConsentGiven(e.target.checked)}
                className="mt-0.5 rounded border-slate-600 bg-slate-800"
              />
              <span className="text-white font-medium">
                I confirm that the student has provided explicit informed consent for biometric embedding
                enrollment.
              </span>
            </label>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl accent-gradient py-3 text-sm font-semibold text-white shadow-lg shadow-blue-500/20 disabled:opacity-50"
          >
            {submitting ? "Enrolling & Encrypting..." : "Complete Registration & Enroll Face"}
          </button>
        </div>

        {/* Multi-Sample Webcam Capture */}
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">
              2. Capture Face Samples ({samples.length}/5)
            </h3>
            {camStatus !== "ready" ? (
              <button
                type="button"
                onClick={startCamera}
                className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600 px-3.5 py-1.5 text-xs font-semibold text-white"
              >
                <Camera className="h-3.5 w-3.5" /> Open Webcam
              </button>
            ) : (
              <button
                type="button"
                onClick={captureSample}
                disabled={samples.length >= 5}
                className="inline-flex items-center gap-1.5 rounded-xl accent-gradient px-3.5 py-1.5 text-xs font-semibold text-white disabled:opacity-50"
              >
                Capture Sample
              </button>
            )}
          </div>

          <p className="text-xs text-violet-300">
            Guide: {anglePrompts[Math.min(samples.length, anglePrompts.length - 1)]}
          </p>

          <div className="aspect-video bg-[#070B16] rounded-xl overflow-hidden border border-slate-800 flex items-center justify-center relative">
            <video ref={videoRef} autoPlay muted playsInline className="w-full h-full object-cover" />
            {camStatus !== "ready" && (
              <p className="absolute text-xs text-slate-400 px-6 text-center">
                {camError || "Click 'Open Webcam' to begin multi-angle sample capture."}
              </p>
            )}
          </div>

          <div className="grid grid-cols-5 gap-2">
            {samples.map((src, idx) => (
              <div key={idx} className="relative group rounded-lg overflow-hidden border border-slate-700 aspect-square">
                <img src={src} alt={`Sample ${idx + 1}`} className="w-full h-full object-cover" />
                <button
                  type="button"
                  onClick={() => setSamples((prev) => prev.filter((_, i) => i !== idx))}
                  className="absolute top-1 right-1 rounded bg-black/70 p-1 text-rose-400 opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))}
          </div>
        </div>
      </form>
    </div>
  );
};
