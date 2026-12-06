export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface Department {
  id: number;
  name: string;
  code: string;
  description?: string;
}

export interface Student {
  id: number;
  student_id: string;
  full_name: string;
  email: string;
  department_id: number;
  department_name?: string;
  department_code?: string;
  course: string;
  year: number;
  phone?: string;
  is_active: boolean;
  biometric_enrolled: boolean;
  attendance_percentage: number;
  embedding_count: number;
  created_at: string;
  updated_at: string;
}

export interface StudentDetail extends Student {
  latest_consent?: {
    id: number;
    consent_given: boolean;
    purpose: string;
    retention_policy: string;
    consent_text_version: string;
    consented_at: string;
    revoked_at?: string;
  };
  total_attendance_days: number;
  present_days: number;
  late_days: number;
}

export interface AttendanceRecord {
  id: number;
  student_db_id: number;
  student_id: string;
  student_name: string;
  department_name?: string;
  session_id: number;
  session_code?: string;
  session_name?: string;
  date: string;
  check_in_time: string;
  check_out_time?: string;
  status: "present" | "late" | "absent";
  recognition_method: string;
  verification_status: string;
  confidence_score?: number;
  liveness_challenge?: string;
  liveness_passed: boolean;
  notes?: string;
  created_at: string;
}

export interface AttendanceSession {
  id: number;
  session_code: string;
  name: string;
  department_id?: number;
  department_name?: string;
  session_date: string;
  start_time: string;
  status: string;
}

export interface DashboardStats {
  total_students: number;
  enrolled_students: number;
  present_today: number;
  late_today: number;
  absent_today: number;
  attendance_percentage: number;
  total_recognition_events: number;
  weekly_trends: {
    day: string;
    date: string;
    present: number;
    late: number;
    absent: number;
    attendance_rate: number;
  }[];
  monthly_trends: {
    label: string;
    present: number;
    late: number;
    absent: number;
    attendance_rate: number;
  }[];
  department_attendance: {
    department_id: number;
    department_name: string;
    department_code: string;
    total_students: number;
    present_today: number;
    attendance_rate: number;
  }[];
  recent_activity: {
    id: number;
    student_id: string;
    student_name: string;
    department_name?: string;
    status: string;
    recognition_method: string;
    confidence_score?: number;
    check_in_time: string;
  }[];
  recent_students: {
    id: number;
    student_id: string;
    full_name: string;
    department_name?: string;
    biometric_enrolled: boolean;
    created_at: string;
  }[];
  alerts: {
    severity: "info" | "warning" | "alert";
    title: string;
    description: string;
  }[];
  system_status: {
    api_healthy: boolean;
    database_connected: boolean;
    active_sessions: number;
    stored_embeddings: number;
    encryption_enabled: boolean;
  };
}

export interface FaceRecognizeResult {
  status:
    | "recognized"
    | "attendance_recorded"
    | "already_marked"
    | "low_confidence_confirm"
    | "unknown"
    | "no_face"
    | "multiple_faces"
    | "liveness_failed";
  message: string;
  face_detected: boolean;
  face_count: number;
  bounding_box?: { x: number; y: number; w: number; h: number };
  student_id?: string;
  student_db_id?: number;
  student_name?: string;
  department_name?: string;
  similarity_score?: number;
  similarity_note: string;
  threshold_used: number;
  attendance_status?: string;
  liveness_verified: boolean;
  liveness_disclaimer: string;
  timestamp: string;
}

export interface SystemSettings {
  recognition_threshold: number;
  low_confidence_margin: number;
  confirm_low_confidence: boolean;
  liveness_enabled: boolean;
  liveness_challenge_mode: "random" | "blink" | "turn_left" | "turn_right";
  late_threshold_minutes: number;
  biometric_retention_days: number;
  face_model_name: string;
  updated_at: string;
}

export interface AuditLog {
  id: number;
  user_id?: number;
  username?: string;
  action: string;
  entity_type: string;
  entity_id?: string;
  details?: string;
  ip_address?: string;
  created_at: string;
}
