import React, { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  CheckCircle2,
  Edit3,
  Eye,
  Plus,
  Search,
  Trash2,
  UserX,
  X,
} from "lucide-react";
import api from "../services/api";
import { AttendanceRecord, Department, Student, StudentDetail } from "../types";

export const StudentsPage: React.FC = () => {
  const navigate = useNavigate();
  const [students, setStudents] = useState<Student[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [search, setSearch] = useState("");
  const [departmentId, setDepartmentId] = useState<string>("");
  const [loading, setLoading] = useState(true);

  const [selectedStudent, setSelectedStudent] = useState<StudentDetail | null>(null);
  const [studentHistory, setStudentHistory] = useState<AttendanceRecord[]>([]);
  const [editingStudent, setEditingStudent] = useState<Student | null>(null);
  const [editForm, setEditForm] = useState({ full_name: "", email: "", course: "", year: 1, phone: "" });
  const [message, setMessage] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [stuRes, deptRes] = await Promise.all([
        api.get<Student[]>("/students", {
          params: {
            search: search || undefined,
            department_id: departmentId ? Number(departmentId) : undefined,
          },
        }),
        api.get<Department[]>("/departments"),
      ]);
      setStudents(stuRes.data);
      setDepartments(deptRes.data);
    } finally {
      setLoading(false);
    }
  }, [search, departmentId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openProfile = async (stu: Student) => {
    try {
      const [detailRes, histRes] = await Promise.all([
        api.get<StudentDetail>(`/students/${stu.id}`),
        api.get<AttendanceRecord[]>(`/attendance/student/${stu.student_id}`),
      ]);
      setSelectedStudent(detailRes.data);
      setStudentHistory(histRes.data);
    } catch (err: any) {
      setMessage(err.response?.data?.detail || "Failed to load student profile.");
    }
  };

  const handleDeleteBiometrics = async (studentId: string) => {
    if (!confirm(`Delete all encrypted biometric embeddings and revoke consent for ${studentId}?`)) return;
    try {
      const res = await api.delete(`/face/${studentId}`);
      setMessage(res.data.message);
      setSelectedStudent(null);
      loadData();
    } catch (err: any) {
      setMessage(err.response?.data?.detail || "Failed to delete biometric data.");
    }
  };

  const handleDeleteStudent = async (stu: Student) => {
    if (!confirm(`Permanently delete student ${stu.full_name} (${stu.student_id})?`)) return;
    try {
      await api.delete(`/students/${stu.id}`);
      setMessage(`Deleted ${stu.full_name}.`);
      loadData();
    } catch (err: any) {
      setMessage(err.response?.data?.detail || "Only administrators can delete students.");
    }
  };

  const openEdit = (stu: Student) => {
    setEditingStudent(stu);
    setEditForm({
      full_name: stu.full_name,
      email: stu.email,
      course: stu.course,
      year: stu.year,
      phone: stu.phone || "",
    });
  };

  const saveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingStudent) return;
    try {
      await api.put(`/students/${editingStudent.id}`, editForm);
      setEditingStudent(null);
      setMessage("Student updated successfully.");
      loadData();
    } catch (err: any) {
      setMessage(err.response?.data?.detail || "Failed to update student.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-white tracking-tight">Student Management</h2>
          <p className="text-sm text-slate-400">
            Manage enrolled profiles, biometric consent, and individual attendance history
          </p>
        </div>
        <button
          onClick={() => navigate("/students/register")}
          className="inline-flex items-center gap-2 rounded-xl accent-gradient px-4 py-2.5 text-xs font-semibold text-white shadow-lg shadow-blue-500/20"
        >
          <Plus className="h-4 w-4" /> Register Student &amp; Face
        </button>
      </div>

      {message && (
        <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/30 px-4 py-3 text-xs text-emerald-300 flex justify-between items-center">
          <span>{message}</span>
          <button onClick={() => setMessage(null)}>
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Filters */}
      <div className="glass-card rounded-2xl p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="absolute left-3.5 top-2.5 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Student ID, name, or email..."
            className="w-full rounded-xl bg-[#0B1020] border border-slate-700/80 pl-10 pr-4 py-2 text-sm text-white placeholder-slate-500 focus:border-blue-500 focus:outline-none"
          />
        </div>
        <select
          value={departmentId}
          onChange={(e) => setDepartmentId(e.target.value)}
          className="rounded-xl bg-[#0B1020] border border-slate-700/80 px-3.5 py-2 text-sm text-white"
        >
          <option value="">All Departments</option>
          {departments.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name} ({d.code})
            </option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="glass-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 bg-slate-900/60 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-5 py-3.5">Student</th>
                <th className="px-5 py-3.5">Department</th>
                <th className="px-5 py-3.5">Course / Year</th>
                <th className="px-5 py-3.5">Biometric</th>
                <th className="px-5 py-3.5">Attendance %</th>
                <th className="px-5 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-5 py-8 text-center text-slate-400">
                    Loading students...
                  </td>
                </tr>
              ) : students.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-8 text-center text-slate-400">
                    No students match your search.
                  </td>
                </tr>
              ) : (
                students.map((stu) => (
                  <tr key={stu.id} className="hover:bg-slate-800/30 transition-colors">
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-white">{stu.full_name}</p>
                      <p className="text-xs text-slate-400">
                        {stu.student_id} • {stu.email}
                      </p>
                    </td>
                    <td className="px-5 py-3.5 text-slate-300">{stu.department_name}</td>
                    <td className="px-5 py-3.5 text-slate-300">
                      {stu.course} (Year {stu.year})
                    </td>
                    <td className="px-5 py-3.5">
                      {stu.biometric_enrolled ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs text-emerald-400">
                          <CheckCircle2 className="h-3.5 w-3.5" /> Enrolled ({stu.embedding_count})
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-slate-700/60 px-2.5 py-0.5 text-xs text-slate-400">
                          <UserX className="h-3.5 w-3.5" /> Not Enrolled
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5 font-semibold text-blue-400">
                      {stu.attendance_percentage}%
                    </td>
                    <td className="px-5 py-3.5 text-right space-x-2">
                      <button
                        onClick={() => openProfile(stu)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
                        title="View Profile"
                      >
                        <Eye className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => openEdit(stu)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-blue-400"
                        title="Edit Student"
                      >
                        <Edit3 className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => handleDeleteStudent(stu)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-rose-400"
                        title="Delete Student"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Profile Modal */}
      {selectedStudent && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="glass-card rounded-2xl max-w-2xl w-full p-6 max-h-[88vh] overflow-y-auto space-y-5">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-lg font-bold text-white">{selectedStudent.full_name}</h3>
                <p className="text-xs text-slate-400">
                  {selectedStudent.student_id} • {selectedStudent.department_name}
                </p>
              </div>
              <button onClick={() => setSelectedStudent(null)} className="text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
                <p className="text-xs text-slate-400">Attendance %</p>
                <p className="text-lg font-bold text-blue-400">{selectedStudent.attendance_percentage}%</p>
              </div>
              <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
                <p className="text-xs text-slate-400">Present Days</p>
                <p className="text-lg font-bold text-emerald-400">{selectedStudent.present_days}</p>
              </div>
              <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
                <p className="text-xs text-slate-400">Late Days</p>
                <p className="text-lg font-bold text-amber-400">{selectedStudent.late_days}</p>
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-4 space-y-2 text-xs">
              <p className="font-semibold text-white">Biometric &amp; DPDP Act 2023 Consent Status</p>
              {selectedStudent.latest_consent ? (
                <>
                  <p className="text-slate-300">
                    Consent Given: <span className="text-emerald-400 font-medium">Yes</span> (
                    {selectedStudent.latest_consent.consent_text_version})
                  </p>
                  <p className="text-slate-400">{selectedStudent.latest_consent.retention_policy}</p>
                  {selectedStudent.latest_consent.revoked_at && (
                    <p className="text-rose-400">
                      Revoked at: {new Date(selectedStudent.latest_consent.revoked_at).toLocaleString()}
                    </p>
                  )}
                </>
              ) : (
                <p className="text-slate-400">No biometric consent record on file.</p>
              )}

              {selectedStudent.biometric_enrolled && (
                <button
                  onClick={() => handleDeleteBiometrics(selectedStudent.student_id)}
                  className="mt-2 rounded-lg bg-rose-500/15 border border-rose-500/30 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/25"
                >
                  Delete Biometric Embeddings &amp; Revoke Consent
                </button>
              )}
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-2">
                Attendance History ({studentHistory.length})
              </h4>
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {studentHistory.map((h) => (
                  <div
                    key={h.id}
                    className="flex justify-between items-center rounded-xl bg-slate-900/50 border border-slate-800/70 px-3 py-2 text-xs"
                  >
                    <span className="text-slate-200">{h.date}</span>
                    <span className="text-slate-400">{h.recognition_method}</span>
                    <span className="capitalize font-semibold text-blue-400">{h.status}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Edit Modal */}
      {editingStudent && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <form onSubmit={saveEdit} className="glass-card rounded-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-base font-bold text-white">Edit {editingStudent.student_id}</h3>
              <button type="button" onClick={() => setEditingStudent(null)} className="text-slate-400">
                <X className="h-5 w-5" />
              </button>
            </div>
            <input
              type="text"
              required
              value={editForm.full_name}
              onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
              placeholder="Full Name"
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
            />
            <input
              type="email"
              required
              value={editForm.email}
              onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
              placeholder="Email"
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
            />
            <input
              type="text"
              required
              value={editForm.course}
              onChange={(e) => setEditForm({ ...editForm, course: e.target.value })}
              placeholder="Course"
              className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
            />
            <div className="grid grid-cols-2 gap-3">
              <input
                type="number"
                min={1}
                max={6}
                value={editForm.year}
                onChange={(e) => setEditForm({ ...editForm, year: Number(e.target.value) })}
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
              />
              <input
                type="text"
                value={editForm.phone}
                onChange={(e) => setEditForm({ ...editForm, phone: e.target.value })}
                placeholder="Phone"
                className="w-full rounded-xl bg-[#0B1020] border border-slate-700 px-3.5 py-2 text-sm text-white"
              />
            </div>
            <button type="submit" className="w-full rounded-xl accent-gradient py-2.5 text-sm font-semibold text-white">
              Save Changes
            </button>
          </form>
        </div>
      )}
    </div>
  );
};
