import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Camera,
  CameraOff,
  CheckCircle2,
  RefreshCw,
  ShieldAlert,
  UserCheck,
} from "lucide-react";
import api from "../services/api";
import { useWebcam } from "../hooks/useWebcam";
import { AttendanceSession, FaceRecognizeResult } from "../types";

export const LiveRecognitionPage: React.FC = () => {
  const { videoRef, status: camStatus, error: camError, startCamera, stopCamera, captureFrameBase64 } =
    useWebcam();
  const overlayCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const processingRef = useRef(false);

  const [sessions, setSessions] = useState<AttendanceSession[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<number | "">("");
  const [challenge, setChallenge] = useState<{ challenge: string; instruction: string; disclaimer: string } | null>(
    null
  );
  const [processing, setProcessing] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);
  const [autoScan, setAutoScan] = useState(false);
  const [result, setResult] = useState<FaceRecognizeResult | null>(null);
  const [history, setHistory] = useState<FaceRecognizeResult[]>([]);
  const [livenessEnabled, setLivenessEnabled] = useState(true);

  const fetchChallenge = async () => {
    const res = await api.get("/face/liveness-challenge");
    setChallenge(res.data);
  };

  useEffect(() => {
    api.get<AttendanceSession[]>("/attendance/sessions").then((res) => {
      setSessions(res.data);
      const active = res.data.find((s) => s.status === "active");
      if (active) setSelectedSessionId(active.id);
    });
    api.get("/face/status").then((res) => setLivenessEnabled(res.data.liveness_enabled));
    fetchChallenge();
  }, []);

  // Draw bounding box on overlay canvas when result changes
  useEffect(() => {
    const canvas = overlayCanvasRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (result?.bounding_box) {
      const { x, y, w, h } = result.bounding_box;
      const color =
        result.status === "attendance_recorded" || result.status === "recognized"
          ? "#10B981"
          : result.status === "already_marked"
          ? "#3B82F6"
          : result.status === "low_confidence_confirm"
          ? "#F59E0B"
          : "#EF4444";

      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.strokeRect(x, y, w, h);
      if (result.student_name) {
        ctx.fillStyle = color;
        ctx.fillRect(x, Math.max(0, y - 26), Math.max(w, 160), 26);
        ctx.fillStyle = "#FFFFFF";
        ctx.font = "600 13px Inter, sans-serif";
        ctx.fillText(result.student_name, x + 6, Math.max(17, y - 8));
      }
    }
  }, [result, videoRef]);

  const runRecognitionScan = async () => {
    if (camStatus !== "ready" || processingRef.current) return;
    processingRef.current = true;
    setProcessing(true);
    setScanError(null);
    try {
      const frames: string[] = [];
      const first = captureFrameBase64();
      if (!first) {
        return;
      }
      frames.push(first);

      if (livenessEnabled) {
        for (let i = 0; i < 3; i++) {
          await new Promise((r) => setTimeout(r, 260));
          const f = captureFrameBase64();
          if (f) frames.push(f);
        }
      }

      const res = await api.post<FaceRecognizeResult>("/face/recognize", {
        image: frames[frames.length - 1],
        session_id: selectedSessionId || null,
        liveness_challenge: livenessEnabled ? challenge?.challenge : null,
        liveness_frames: livenessEnabled ? frames : null,
        auto_mark: true,
      });
      setResult(res.data);
      if (res.data.face_detected) {
        setHistory((prev) => [res.data, ...prev].slice(0, 10));
      }
    } catch (err: any) {
      const detail = err?.response?.data?.detail;
      setScanError(typeof detail === "string" ? detail : "Recognition request failed.");
    } finally {
      processingRef.current = false;
      setProcessing(false);
    }
  };

  useEffect(() => {
    if (!autoScan || camStatus !== "ready") return;
    const id = setInterval(() => {
      runRecognitionScan();
    }, 3000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoScan, camStatus, selectedSessionId, livenessEnabled, challenge]);

  const handleConfirmMatch = async (confirmed: boolean) => {
    if (!result?.student_id || result.similarity_score == null) return;
    const res = await api.post("/face/confirm", {
      student_id: result.student_id,
      session_id: selectedSessionId || null,
      similarity_score: result.similarity_score,
      confirmed,
      liveness_challenge: challenge?.challenge,
      liveness_verified: result.liveness_verified,
    });
    setResult({
      ...result,
      status: confirmed ? res.data.status : "unknown",
      message: res.data.message,
    });
  };

  const statusBadge = () => {
    if (camStatus === "unavailable") return { label: "Camera unavailable", cls: "bg-rose-500/15 text-rose-400" };
    if (processing) return { label: "Processing", cls: "bg-blue-500/15 text-blue-400" };
    if (!result) return { label: "Ready", cls: "bg-slate-700/60 text-slate-300" };
    switch (result.status) {
      case "attendance_recorded":
        return { label: "Attendance recorded", cls: "bg-emerald-500/15 text-emerald-400" };
      case "already_marked":
        return { label: "Already marked", cls: "bg-blue-500/15 text-blue-400" };
      case "recognized":
        return { label: "Recognized", cls: "bg-emerald-500/15 text-emerald-400" };
      case "low_confidence_confirm":
        return { label: "Confirm Match", cls: "bg-amber-500/15 text-amber-400" };
      case "unknown":
        return { label: "Unknown person", cls: "bg-rose-500/15 text-rose-400" };
      case "liveness_failed":
        return { label: "Liveness Failed", cls: "bg-amber-500/15 text-amber-400" };
      case "multiple_faces":
        return { label: "Multiple faces", cls: "bg-amber-500/15 text-amber-400" };
      default:
        return { label: "No face detected", cls: "bg-slate-700/60 text-slate-300" };
    }
  };

  const badge = statusBadge();

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Live Face Recognition</h2>
          <p className="text-sm text-slate-400">
            Real-time webcam recognition with prototype-level liveness verification
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={selectedSessionId}
            onChange={(e) => setSelectedSessionId(e.target.value ? Number(e.target.value) : "")}
            className="rounded-xl bg-[#11182B] border border-slate-700 px-3 py-2 text-xs text-white"
          >
            <option value="">Auto Today&apos;s Session</option>
            {sessions.map((s) => (
              <option key={s.id} value={s.id}>
                {s.session_code} — {s.name}
              </option>
            ))}
          </select>

          {camStatus !== "ready" ? (
            <button
              onClick={startCamera}
              className="inline-flex items-center gap-2 rounded-xl accent-gradient px-4 py-2 text-xs font-semibold text-white"
            >
              <Camera className="h-4 w-4" /> Enable Camera
            </button>
          ) : (
            <button
              onClick={stopCamera}
              className="inline-flex items-center gap-2 rounded-xl bg-slate-800 border border-slate-700 px-4 py-2 text-xs font-semibold text-slate-200"
            >
              <CameraOff className="h-4 w-4" /> Stop Camera
            </button>
          )}
        </div>
      </div>

      {/* Prototype Liveness Banner */}
      {livenessEnabled && challenge && (
        <div className="glass-card rounded-2xl p-4 border-l-4 border-l-violet-500 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-start gap-3">
            <ShieldAlert className="h-5 w-5 text-violet-400 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold text-white">
                Prototype Liveness Challenge: <span className="text-violet-300">{challenge.instruction}</span>
              </p>
              <p className="text-xs text-slate-400 mt-0.5">{challenge.disclaimer}</p>
            </div>
          </div>
          <button
            onClick={fetchChallenge}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-800 px-3 py-1.5 text-xs text-slate-300 hover:text-white shrink-0"
          >
            <RefreshCw className="h-3.5 w-3.5" /> New Challenge
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Camera Preview */}
        <div className="lg:col-span-2 glass-card rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <span className={`rounded-full px-3 py-1 text-xs font-semibold ${badge.cls}`}>{badge.label}</span>
            <div className="flex items-center gap-3">
              <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                <input
                  type="checkbox"
                  checked={autoScan}
                  onChange={(e) => setAutoScan(e.target.checked)}
                  className="rounded border-slate-600 bg-slate-800"
                />
                Auto-scan every 3s
              </label>
              <button
                onClick={runRecognitionScan}
                disabled={camStatus !== "ready" || processing}
                className="rounded-xl accent-gradient px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
              >
                {processing ? "Scanning..." : "Capture & Recognize"}
              </button>
            </div>
          </div>

          <div className="relative aspect-video bg-[#070B16] rounded-xl overflow-hidden border border-slate-800 flex items-center justify-center">
            <video ref={videoRef} autoPlay muted playsInline className="w-full h-full object-cover" />
            <canvas ref={overlayCanvasRef} className="absolute inset-0 w-full h-full pointer-events-none" />
            {camStatus !== "ready" && (
              <div className="absolute inset-0 flex flex-col items-center justify-center text-center p-6 bg-[#070B16]/90">
                <CameraOff className="h-10 w-10 text-slate-500 mb-3" />
                <p className="text-sm font-medium text-slate-300">
                  {camError || "Click 'Enable Camera' to start live facial recognition."}
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Recognition Result Panel */}
        <div className="space-y-4">
          <div className="glass-card rounded-2xl p-5 space-y-3">
            <h3 className="text-sm font-semibold text-white">Recognition Result</h3>
            {scanError && (
              <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 px-3 py-2 text-xs text-rose-300">
                {scanError}
              </div>
            )}
            {!result ? (
              <p className="text-xs text-slate-400">No scan performed yet.</p>
            ) : (
              <div className="space-y-3 text-xs">
                <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3.5 space-y-2">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Matched Student</span>
                    <span className="font-semibold text-white">{result.student_name || "—"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Student ID</span>
                    <span className="text-slate-200">{result.student_id || "—"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Cosine Similarity</span>
                    <span className="text-blue-400 font-semibold">
                      {typeof result.similarity_score === "number" ? result.similarity_score.toFixed(3) : "—"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Threshold</span>
                    <span className="text-slate-300">{result.threshold_used}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Attendance Status</span>
                    <span className="capitalize text-emerald-400 font-medium">
                      {result.attendance_status || "—"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Timestamp</span>
                    <span className="text-slate-300">
                      {new Date(result.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                </div>

                <p className="text-[11px] text-slate-400">{result.similarity_note}</p>
                <p className="text-xs text-slate-200">{result.message}</p>

                {result.status === "low_confidence_confirm" && (
                  <div className="rounded-xl bg-amber-500/10 border border-amber-500/30 p-3 space-y-2">
                    <div className="flex items-center gap-2 text-amber-300 font-semibold">
                      <AlertTriangle className="h-4 w-4" />
                      <span>Operator Confirmation Required</span>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleConfirmMatch(true)}
                        className="flex-1 rounded-lg bg-emerald-600 py-1.5 text-white font-semibold hover:bg-emerald-500"
                      >
                        Confirm Match
                      </button>
                      <button
                        onClick={() => handleConfirmMatch(false)}
                        className="flex-1 rounded-lg bg-slate-700 py-1.5 text-slate-200 hover:bg-slate-600"
                      >
                        Reject
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="glass-card rounded-2xl p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Recent Live Feed</h3>
            <div className="space-y-2 max-h-56 overflow-y-auto">
              {history.length === 0 && <p className="text-xs text-slate-500">No scans in this session.</p>}
              {history.map((h, i) => (
                <div
                  key={i}
                  className="flex items-center justify-between rounded-xl bg-slate-900/60 border border-slate-800/70 px-3 py-2 text-xs"
                >
                  <div className="flex items-center gap-2">
                    {h.status === "attendance_recorded" || h.status === "already_marked" ? (
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                    ) : (
                      <UserCheck className="h-3.5 w-3.5 text-slate-400" />
                    )}
                    <span className="text-slate-200">{h.student_name || "Unknown"}</span>
                  </div>
                  <span className="text-slate-400">{new Date(h.timestamp).toLocaleTimeString()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
