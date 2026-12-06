import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api from "../services/api";
import { DashboardStats, Student } from "../types";

export const AnalyticsPage: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [students, setStudents] = useState<Student[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<DashboardStats>("/analytics/dashboard"),
      api.get<Student[]>("/students"),
    ])
      .then(([sRes, stuRes]) => {
        setStats(sRes.data);
        setStudents(stuRes.data);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-slate-400 text-sm py-12 text-center">Loading analytics...</div>;
  if (!stats) return <div className="text-rose-400 text-sm py-12 text-center">Failed to load analytics.</div>;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white tracking-tight">Attendance Analytics</h2>
        <p className="text-sm text-slate-400">
          Database-driven absentee trends, late arrival patterns, and individual percentages
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Attendance Rate % (Last 7 Days)</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={stats.weekly_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="day" stroke="#94A3B8" fontSize={12} />
                <YAxis domain={[0, 100]} stroke="#94A3B8" fontSize={12} />
                <Tooltip contentStyle={{ backgroundColor: "#0F172A", borderColor: "#334155", borderRadius: 12 }} />
                <Line type="monotone" dataKey="attendance_rate" stroke="#3B82F6" strokeWidth={2.5} dot={{ r: 4 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Absentee &amp; Late Arrival Trends</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.weekly_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="day" stroke="#94A3B8" fontSize={12} />
                <YAxis stroke="#94A3B8" fontSize={12} />
                <Tooltip contentStyle={{ backgroundColor: "#0F172A", borderColor: "#334155", borderRadius: 12 }} />
                <Bar dataKey="late" fill="#F59E0B" radius={[6, 6, 0, 0]} />
                <Bar dataKey="absent" fill="#EF4444" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="glass-card rounded-2xl p-5">
        <h3 className="text-sm font-semibold text-white mb-4">Individual Student Attendance Breakdown</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="py-3 px-4">Student</th>
                <th className="py-3 px-4">Department</th>
                <th className="py-3 px-4">Course</th>
                <th className="py-3 px-4">Attendance %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {students.map((s) => (
                <tr key={s.id}>
                  <td className="py-3 px-4">
                    <p className="font-medium text-white">{s.full_name}</p>
                    <p className="text-xs text-slate-400">{s.student_id}</p>
                  </td>
                  <td className="py-3 px-4 text-slate-300">{s.department_name}</td>
                  <td className="py-3 px-4 text-slate-300">{s.course}</td>
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-3">
                      <div className="w-28 h-2 rounded-full bg-slate-800 overflow-hidden">
                        <div
                          className="h-full accent-gradient"
                          style={{ width: `${Math.min(100, s.attendance_percentage)}%` }}
                        />
                      </div>
                      <span className="text-xs font-semibold text-blue-400">{s.attendance_percentage}%</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
