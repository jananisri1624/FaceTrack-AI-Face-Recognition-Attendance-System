import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Camera,
  CheckCircle2,
  Percent,
  Shield,
  UserCheck,
  UserX,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api from "../services/api";
import { DashboardStats } from "../types";

export const DashboardPage: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [cameraAvailable, setCameraAvailable] = useState<boolean | null>(null);

  useEffect(() => {
    api
      .get<DashboardStats>("/analytics/dashboard")
      .then((res) => setStats(res.data))
      .finally(() => setLoading(false));

    if (navigator.mediaDevices?.enumerateDevices) {
      navigator.mediaDevices
        .enumerateDevices()
        .then((devices) => {
          setCameraAvailable(devices.some((d) => d.kind === "videoinput"));
        })
        .catch(() => setCameraAvailable(false));
    } else {
      setCameraAvailable(false);
    }
  }, []);

  if (loading) {
    return <div className="text-slate-400 text-sm py-12 text-center">Loading dashboard analytics...</div>;
  }

  if (!stats) {
    return <div className="text-rose-400 text-sm py-12 text-center">Failed to load dashboard data.</div>;
  }

  const distributionData = [
    { name: "Present", value: stats.present_today, color: "#3B82F6" },
    { name: "Late", value: stats.late_today, color: "#F59E0B" },
    { name: "Absent", value: stats.absent_today, color: "#EF4444" },
  ];

  const kpis = [
    {
      label: "Total Registered Students",
      value: stats.total_students,
      sub: `${stats.enrolled_students} biometric enrolled`,
      icon: Users,
      accent: "text-blue-400 bg-blue-500/10 border-blue-500/20",
    },
    {
      label: "Present Today",
      value: stats.present_today + stats.late_today,
      sub: `${stats.late_today} late arrival(s)`,
      icon: UserCheck,
      accent: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
    },
    {
      label: "Absent Today",
      value: stats.absent_today,
      sub: "Pending check-in",
      icon: UserX,
      accent: "text-rose-400 bg-rose-500/10 border-rose-500/20",
    },
    {
      label: "Attendance Rate",
      value: `${stats.attendance_percentage}%`,
      sub: "Daily overall ratio",
      icon: Percent,
      accent: "text-violet-400 bg-violet-500/10 border-violet-500/20",
    },
    {
      label: "Recognition Events",
      value: stats.total_recognition_events,
      sub: "Verified face scans",
      icon: Camera,
      accent: "text-cyan-400 bg-cyan-500/10 border-cyan-500/20",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Executive Overview</h2>
          <p className="text-sm text-slate-400">
            Real-time attendance telemetry and biometric system health
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 border ${
              cameraAvailable
                ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/30"
                : "bg-amber-500/10 text-amber-400 border-amber-500/30"
            }`}
          >
            <Camera className="h-3.5 w-3.5" />
            {cameraAvailable ? "Camera Detected" : "No Camera / Permission Pending"}
          </span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div key={kpi.label} className="glass-card rounded-2xl p-5 transition-transform hover:-translate-y-0.5">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-medium text-slate-400">{kpi.label}</span>
                <div className={`rounded-xl p-2 border ${kpi.accent}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <div className="text-2xl font-bold text-white">{kpi.value}</div>
              <p className="text-xs text-slate-400 mt-1">{kpi.sub}</p>
            </div>
          );
        })}
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Weekly Attendance Trends</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={stats.weekly_trends}>
                <defs>
                  <linearGradient id="presentGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.4} />
                    <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="day" stroke="#94A3B8" fontSize={12} />
                <YAxis stroke="#94A3B8" fontSize={12} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0F172A", borderColor: "#334155", borderRadius: 12 }}
                />
                <Area type="monotone" dataKey="present" stroke="#3B82F6" fill="url(#presentGrad)" strokeWidth={2} />
                <Area type="monotone" dataKey="late" stroke="#F59E0B" fillOpacity={0} strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Today&apos;s Distribution</h3>
          <div className="h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={distributionData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={78}
                  paddingAngle={4}
                >
                  {distributionData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: "#0F172A", borderColor: "#334155", borderRadius: 12 }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex justify-center gap-5 text-xs mt-2">
            {distributionData.map((d) => (
              <div key={d.name} className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: d.color }} />
                <span className="text-slate-300">
                  {d.name}: {d.value}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Monthly Attendance Trends (Weekly Buckets)</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.monthly_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="label" stroke="#94A3B8" fontSize={12} />
                <YAxis stroke="#94A3B8" fontSize={12} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0F172A", borderColor: "#334155", borderRadius: 12 }}
                />
                <Bar dataKey="present" fill="#3B82F6" radius={[6, 6, 0, 0]} />
                <Bar dataKey="late" fill="#8B5CF6" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Department-Wise Attendance Today</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={stats.department_attendance} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis type="number" domain={[0, 100]} stroke="#94A3B8" fontSize={12} />
                <YAxis type="category" dataKey="department_code" stroke="#94A3B8" fontSize={12} width={60} />
                <Tooltip
                  contentStyle={{ backgroundColor: "#0F172A", borderColor: "#334155", borderRadius: 12 }}
                />
                <Bar dataKey="attendance_rate" fill="#8B5CF6" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Activity, Students, Alerts & Status */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Recent Attendance Activity</h3>
          <div className="space-y-3">
            {stats.recent_activity.length === 0 && (
              <p className="text-xs text-slate-500">No recent attendance events.</p>
            )}
            {stats.recent_activity.map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between rounded-xl bg-slate-900/60 border border-slate-800/80 px-3.5 py-2.5"
              >
                <div>
                  <p className="text-sm font-medium text-white">{item.student_name}</p>
                  <p className="text-xs text-slate-400">
                    {item.student_id} • {item.recognition_method}
                  </p>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium capitalize ${
                    item.status === "present"
                      ? "bg-emerald-500/15 text-emerald-400"
                      : item.status === "late"
                      ? "bg-amber-500/15 text-amber-400"
                      : "bg-rose-500/15 text-rose-400"
                  }`}
                >
                  {item.status}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Recently Registered Students</h3>
          <div className="space-y-3">
            {stats.recent_students.map((stu) => (
              <div
                key={stu.id}
                className="flex items-center justify-between rounded-xl bg-slate-900/60 border border-slate-800/80 px-3.5 py-2.5"
              >
                <div>
                  <p className="text-sm font-medium text-white">{stu.full_name}</p>
                  <p className="text-xs text-slate-400">
                    {stu.student_id} • {stu.department_name}
                  </p>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${
                    stu.biometric_enrolled
                      ? "bg-blue-500/15 text-blue-400"
                      : "bg-slate-700/60 text-slate-400"
                  }`}
                >
                  {stu.biometric_enrolled ? "Enrolled" : "Pending"}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="space-y-4">
          <div className="glass-card rounded-2xl p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Attendance Alerts</h3>
            <div className="space-y-2.5">
              {stats.alerts.length === 0 ? (
                <div className="flex items-center gap-2 text-xs text-emerald-400">
                  <CheckCircle2 className="h-4 w-4" />
                  <span>All systems nominal. No active alerts.</span>
                </div>
              ) : (
                stats.alerts.map((a, idx) => (
                  <div
                    key={idx}
                    className="flex items-start gap-2.5 rounded-xl bg-amber-500/10 border border-amber-500/20 p-3"
                  >
                    <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
                    <div>
                      <p className="text-xs font-semibold text-amber-300">{a.title}</p>
                      <p className="text-xs text-slate-300 mt-0.5">{a.description}</p>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="glass-card rounded-2xl p-5">
            <h3 className="text-sm font-semibold text-white mb-3">System Status</h3>
            <div className="space-y-2 text-xs">
              <div className="flex justify-between text-slate-300">
                <span className="flex items-center gap-1.5">
                  <Activity className="h-3.5 w-3.5 text-emerald-400" /> FastAPI Engine
                </span>
                <span className="text-emerald-400 font-medium">Online</span>
              </div>
              <div className="flex justify-between text-slate-300">
                <span className="flex items-center gap-1.5">
                  <Shield className="h-3.5 w-3.5 text-blue-400" /> Biometric Encryption
                </span>
                <span className="text-blue-400 font-medium">Fernet AES-128</span>
              </div>
              <div className="flex justify-between text-slate-300">
                <span>Active Sessions</span>
                <span className="text-white font-medium">{stats.system_status.active_sessions}</span>
              </div>
              <div className="flex justify-between text-slate-300">
                <span>Stored Embeddings</span>
                <span className="text-white font-medium">{stats.system_status.stored_embeddings}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
