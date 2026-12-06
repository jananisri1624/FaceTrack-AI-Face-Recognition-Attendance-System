import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText } from "lucide-react";
import api from "../services/api";
import { AttendanceRecord, Department } from "../types";

export const ReportsPage: React.FC = () => {
  const [departments, setDepartments] = useState<Department[]>([]);
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [studentId, setStudentId] = useState("");
  const [preview, setPreview] = useState<AttendanceRecord[]>([]);
  const [downloading, setDownloading] = useState<string | null>(null);

  useEffect(() => {
    api.get<Department[]>("/departments").then((r) => setDepartments(r.data));
  }, []);

  useEffect(() => {
    api
      .get<AttendanceRecord[]>("/attendance", {
        params: {
          start_date: startDate || undefined,
          end_date: endDate || undefined,
          department_id: departmentId ? Number(departmentId) : undefined,
          search: studentId || undefined,
        },
      })
      .then((r) => setPreview(r.data.slice(0, 20)));
  }, [startDate, endDate, departmentId, studentId]);

  const downloadFile = async (format: "csv" | "excel" | "pdf") => {
    setDownloading(format);
    try {
      const res = await api.get(`/reports/${format}`, {
        params: {
          start_date: startDate || undefined,
          end_date: endDate || undefined,
          department_id: departmentId ? Number(departmentId) : undefined,
          student_id: studentId || undefined,
        },
        responseType: "blob",
      });
      const ext = format === "excel" ? "xlsx" : format;
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `facetrack_attendance_report.${ext}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white tracking-tight">Reports &amp; Exports</h2>
        <p className="text-sm text-slate-400">
          Generate and download CSV, Excel, and PDF attendance reports filtered by date, department, or student
        </p>
      </div>

      <div className="glass-card rounded-2xl p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Start Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">End Date</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Department</label>
            <select
              value={departmentId}
              onChange={(e) => setDepartmentId(e.target.value)}
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
            >
              <option value="">All Departments</option>
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Student ID (Optional)</label>
            <input
              type="text"
              value={studentId}
              onChange={(e) => setStudentId(e.target.value)}
              placeholder="e.g. STU-2026-001"
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3 py-2 text-xs text-white"
            />
          </div>
        </div>

        <div className="flex flex-wrap gap-3 pt-2">
          <button
            onClick={() => downloadFile("csv")}
            disabled={downloading !== null}
            className="inline-flex items-center gap-2 rounded-xl bg-blue-600/20 border border-blue-500/30 px-4 py-2.5 text-xs font-semibold text-blue-300 hover:bg-blue-600/30"
          >
            <Download className="h-4 w-4" />
            {downloading === "csv" ? "Exporting..." : "Export CSV"}
          </button>
          <button
            onClick={() => downloadFile("excel")}
            disabled={downloading !== null}
            className="inline-flex items-center gap-2 rounded-xl bg-emerald-600/20 border border-emerald-500/30 px-4 py-2.5 text-xs font-semibold text-emerald-300 hover:bg-emerald-600/30"
          >
            <FileSpreadsheet className="h-4 w-4" />
            {downloading === "excel" ? "Exporting..." : "Export Excel (.xlsx)"}
          </button>
          <button
            onClick={() => downloadFile("pdf")}
            disabled={downloading !== null}
            className="inline-flex items-center gap-2 rounded-xl bg-violet-600/20 border border-violet-500/30 px-4 py-2.5 text-xs font-semibold text-violet-300 hover:bg-violet-600/30"
          >
            <FileText className="h-4 w-4" />
            {downloading === "pdf" ? "Generating PDF..." : "Export PDF Report"}
          </button>
        </div>
      </div>

      <div className="glass-card rounded-2xl p-5">
        <h3 className="text-sm font-semibold text-white mb-3">Report Preview (Top 20 Matching Rows)</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400 uppercase">
              <tr>
                <th className="py-2.5 px-3">Date</th>
                <th className="py-2.5 px-3">Student ID</th>
                <th className="py-2.5 px-3">Name</th>
                <th className="py-2.5 px-3">Department</th>
                <th className="py-2.5 px-3">Status</th>
                <th className="py-2.5 px-3">Method</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {preview.map((row) => (
                <tr key={row.id}>
                  <td className="py-2.5 px-3 text-slate-300">{row.date}</td>
                  <td className="py-2.5 px-3 text-slate-300">{row.student_id}</td>
                  <td className="py-2.5 px-3 text-white font-medium">{row.student_name}</td>
                  <td className="py-2.5 px-3 text-slate-300">{row.department_name}</td>
                  <td className="py-2.5 px-3 capitalize text-blue-400">{row.status}</td>
                  <td className="py-2.5 px-3 text-slate-400">{row.recognition_method}</td>
                </tr>
              ))}
              {preview.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-6 text-center text-slate-500">
                    No matching records for current filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
