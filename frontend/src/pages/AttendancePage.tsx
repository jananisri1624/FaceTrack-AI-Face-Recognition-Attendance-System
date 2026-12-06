import React, { useCallback, useEffect, useState } from "react";
import { Edit3, Plus, Search, X } from "lucide-react";
import api from "../services/api";
import { AttendanceRecord, Department } from "../types";

export const AttendancePage: React.FC = () => {
  const [records, setRecords] = useState<AttendanceRecord[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [search, setSearch] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [loading, setLoading] = useState(true);

  const [showManual, setShowManual] = useState(false);
  const [manualForm, setManualForm] = useState({ student_id: "", status: "present", notes: "" });
  const [correcting, setCorrecting] = useState<AttendanceRecord | null>(null);
  const [corrForm, setCorrForm] = useState({ status: "present", reason: "" });
  const [feedback, setFeedback] = useState<string | null>(null);

  const loadRecords = useCallback(async () => {
    setLoading(true);
    try {
      const [attRes, deptRes] = await Promise.all([
        api.get<AttendanceRecord[]>("/attendance", {
          params: {
            search: search || undefined,
            department_id: departmentId ? Number(departmentId) : undefined,
            status: statusFilter || undefined,
            start_date: startDate || undefined,
            end_date: endDate || undefined,
          },
        }),
        api.get<Department[]>("/departments"),
      ]);
      setRecords(attRes.data);
      setDepartments(deptRes.data);
    } finally {
      setLoading(false);
    }
  }, [search, departmentId, statusFilter, startDate, endDate]);

  useEffect(() => {
    loadRecords();
  }, [loadRecords]);

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/attendance/mark", manualForm);
      setShowManual(false);
      setManualForm({ student_id: "", status: "present", notes: "" });
      setFeedback("Manual attendance recorded and logged in audit trail.");
      loadRecords();
    } catch (err: any) {
      setFeedback(err.response?.data?.detail || "Failed to record manual attendance.");
    }
  };

  const handleCorrectionSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!correcting) return;
    try {
      await api.put(`/attendance/${correcting.id}`, corrForm);
      setCorrecting(null);
      setFeedback("Attendance corrected with admin audit log.");
      loadRecords();
    } catch (err: any) {
      setFeedback(err.response?.data?.detail || "Correction failed.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Attendance Records</h2>
          <p className="text-sm text-slate-400">
            Filterable daily/weekly/monthly logs, manual entry, and audited corrections
          </p>
        </div>
        <button
          onClick={() => setShowManual(true)}
          className="inline-flex items-center gap-2 rounded-xl accent-gradient px-4 py-2.5 text-xs font-semibold text-white"
        >
          <Plus className="h-4 w-4" /> Manual Entry
        </button>
      </div>

      {feedback && (
        <div className="rounded-xl bg-blue-500/10 border border-blue-500/30 px-4 py-3 text-xs text-blue-300 flex justify-between items-center">
          <span>{feedback}</span>
          <button onClick={() => setFeedback(null)}>
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Filters */}
      <div className="glass-card rounded-2xl p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="relative">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Student ID or Name"
            className="w-full rounded-xl bg-[#0B1020] border border-slate-700 pl-9 pr-3 py-2 text-xs text-white"
          />
        </div>
        <select
          value={departmentId}
          onChange={(e) => setDepartmentId(e.target.value)}
          className="rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
        >
          <option value="">All Departments</option>
          {departments.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
        >
          <option value="">All Statuses</option>
          <option value="present">Present</option>
          <option value="late">Late</option>
          <option value="absent">Absent</option>
        </select>
        <input
          type="date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
        />
        <input
          type="date"
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
          className="rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
        />
      </div>

      {/* Table */}
      <div className="glass-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 bg-slate-900/60 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-5 py-3.5">Student</th>
                <th className="px-5 py-3.5">Session</th>
                <th className="px-5 py-3.5">Date / Time</th>
                <th className="px-5 py-3.5">Method &amp; Verification</th>
                <th className="px-5 py-3.5">Status</th>
                <th className="px-5 py-3.5 text-right">Correct</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-5 py-8 text-center text-slate-400">
                    Loading records...
                  </td>
                </tr>
              ) : records.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-8 text-center text-slate-400">
                    No attendance records found.
                  </td>
                </tr>
              ) : (
                records.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-800/30">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-white">{r.student_name}</p>
                      <p className="text-xs text-slate-400">
                        {r.student_id} • {r.department_name}
                      </p>
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-300">{r.session_code}</td>
                    <td className="px-5 py-3.5 text-xs text-slate-300">
                      <p>{r.date}</p>
                      <p className="text-slate-400">{new Date(r.check_in_time).toLocaleTimeString()}</p>
                    </td>
                    <td className="px-5 py-3.5 text-xs">
                      <p className="text-slate-200">{r.recognition_method}</p>
                      <p className="text-slate-400">
                        {r.verification_status}
                        {r.confidence_score ? ` (${r.confidence_score.toFixed(3)})` : ""}
                      </p>
                    </td>
                    <td className="px-5 py-3.5">
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                          r.status === "present"
                            ? "bg-emerald-500/15 text-emerald-400"
                            : r.status === "late"
                            ? "bg-amber-500/15 text-amber-400"
                            : "bg-rose-500/15 text-rose-400"
                        }`}
                      >
                        {r.status}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        onClick={() => {
                          setCorrecting(r);
                          setCorrForm({ status: r.status, reason: "" });
                        }}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-blue-400"
                        title="Admin Correction"
                      >
                        <Edit3 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Manual Entry Modal */}
      {showManual && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <form onSubmit={handleManualSubmit} className="glass-card rounded-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-base font-bold text-white">Manual Attendance Entry</h3>
              <button type="button" onClick={() => setShowManual(false)} className="text-slate-400">
                <X className="h-5 w-5" />
              </button>
            </div>
            <input
              type="text"
              required
              value={manualForm.student_id}
              onChange={(e) => setManualForm({ ...manualForm, student_id: e.target.value })}
              placeholder="Student ID (e.g. STU-2026-006)"
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
            />
            <select
              value={manualForm.status}
              onChange={(e) => setManualForm({ ...manualForm, status: e.target.value })}
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
            >
              <option value="present">Present</option>
              <option value="late">Late</option>
              <option value="absent">Absent</option>
            </select>
            <textarea
              value={manualForm.notes}
              onChange={(e) => setManualForm({ ...manualForm, notes: e.target.value })}
              placeholder="Reason / Notes"
              rows={2}
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
            />
            <button type="submit" className="w-full rounded-xl accent-gradient py-2.5 text-sm font-semibold text-white">
              Submit Entry
            </button>
          </form>
        </div>
      )}

      {/* Correction Modal */}
      {correcting && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <form onSubmit={handleCorrectionSubmit} className="glass-card rounded-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-base font-bold text-white">
                Correct Attendance: {correcting.student_name}
              </h3>
              <button type="button" onClick={() => setCorrecting(null)} className="text-slate-400">
                <X className="h-5 w-5" />
              </button>
            </div>
            <select
              value={corrForm.status}
              onChange={(e) => setCorrForm({ ...corrForm, status: e.target.value })}
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
            >
              <option value="present">Present</option>
              <option value="late">Late</option>
              <option value="absent">Absent</option>
            </select>
            <textarea
              required
              minLength={5}
              value={corrForm.reason}
              onChange={(e) => setCorrForm({ ...corrForm, reason: e.target.value })}
              placeholder="Audit reason for correction (required)..."
              rows={3}
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
            />
            <button type="submit" className="w-full rounded-xl accent-gradient py-2.5 text-sm font-semibold text-white">
              Save Audited Correction
            </button>
          </form>
        </div>
      )}
    </div>
  );
};
