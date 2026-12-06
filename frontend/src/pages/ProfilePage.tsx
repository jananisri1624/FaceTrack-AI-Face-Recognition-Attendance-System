import React, { useEffect, useState } from "react";
import { KeyRound, Shield, UserCircle } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";
import { AuditLog } from "../types";

export const ProfilePage: React.FC = () => {
  const { user } = useAuth();
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    if (user?.role === "admin") {
      api
        .get<AuditLog[]>("/audit-logs", { params: { limit: 20 } })
        .then((r) => setAuditLogs(r.data))
        .catch(() => {});
    }
  }, [user]);

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    try {
      const res = await api.post("/auth/change-password", {
        current_password: currentPassword,
        new_password: newPassword,
      });
      setMessage(res.data.message);
      setCurrentPassword("");
      setNewPassword("");
    } catch (err: any) {
      setMessage(err.response?.data?.detail || "Failed to update password.");
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h2 className="text-2xl font-bold text-white tracking-tight">Admin Profile &amp; Security</h2>
        <p className="text-sm text-slate-400">Account details, password management, and security audit trail</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-4">
            <UserCircle className="h-14 w-14 text-blue-400" />
            <div>
              <h3 className="text-lg font-bold text-white">{user?.full_name}</h3>
              <p className="text-xs text-slate-400">
                @{user?.username} • {user?.email}
              </p>
              <span className="inline-flex items-center gap-1 mt-1.5 rounded-full bg-violet-500/15 px-2.5 py-0.5 text-[11px] font-semibold uppercase text-violet-300">
                <Shield className="h-3 w-3" /> {user?.role}
              </span>
            </div>
          </div>
        </div>

        <form onSubmit={handlePasswordChange} className="glass-card rounded-2xl p-6 space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <KeyRound className="h-4 w-4 text-blue-400" />
            <span>Change Password</span>
          </div>
          {message && <p className="text-xs text-blue-300">{message}</p>}
          <input
            type="password"
            required
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.target.value)}
            placeholder="Current Password"
            className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-xs text-white"
          />
          <input
            type="password"
            required
            minLength={8}
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            placeholder="New Password (min 8 chars)"
            className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-xs text-white"
          />
          <button type="submit" className="rounded-xl accent-gradient px-4 py-2 text-xs font-semibold text-white">
            Update Password
          </button>
        </form>
      </div>

      {user?.role === "admin" && (
        <div className="glass-card rounded-2xl p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Recent Security Audit Logs</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400 uppercase">
                <tr>
                  <th className="py-2.5 px-3">Timestamp</th>
                  <th className="py-2.5 px-3">Action</th>
                  <th className="py-2.5 px-3">User</th>
                  <th className="py-2.5 px-3">Entity</th>
                  <th className="py-2.5 px-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td className="py-2.5 px-3 text-slate-400">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="py-2.5 px-3 font-semibold text-blue-400">{log.action}</td>
                    <td className="py-2.5 px-3 text-slate-200">{log.username || "system"}</td>
                    <td className="py-2.5 px-3 text-slate-300">
                      {log.entity_type} #{log.entity_id}
                    </td>
                    <td className="py-2.5 px-3 text-slate-400 max-w-xs truncate">{log.details}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
