# FaceTrack AI — REST API Documentation

Base URL: `http://127.0.0.1:8000/api`  
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

## Authentication
| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `POST` | `/api/auth/login` | Authenticate user and return JWT bearer token | Public (Rate Limited) |
| `POST` | `/api/auth/logout` | Record logout in audit log | Bearer JWT |
| `GET` | `/api/auth/me` | Return current authenticated user profile | Bearer JWT |
| `POST` | `/api/auth/change-password` | Update current user password | Bearer JWT |

## Students & Departments
| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `GET` | `/api/departments` | List all departments | Bearer JWT |
| `POST` | `/api/departments` | Create a new department | Admin |
| `GET` | `/api/students` | List/search/filter students | Bearer JWT |
| `POST` | `/api/students` | Register a new student (prevents duplicate ID/email) | Admin / Operator |
| `GET` | `/api/students/{id}` | Get student detail, attendance stats, and consent | Bearer JWT |
| `PUT` | `/api/students/{id}` | Update student metadata | Admin / Operator |
| `DELETE` | `/api/students/{id}` | Delete student and cascade biometric/attendance records | Admin |

## Face Recognition & Biometrics
| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `GET` | `/api/face/status` | Get engine readiness, model, threshold, and counts | Bearer JWT |
| `GET` | `/api/face/liveness-challenge` | Get randomized prototype liveness instruction | Bearer JWT |
| `POST` | `/api/face/register` | Validate consent & single-face samples, store encrypted embeddings | Admin / Operator |
| `POST` | `/api/face/recognize` | Detect face, verify liveness, match embedding, mark attendance | Admin / Operator (Rate Limited) |
| `POST` | `/api/face/confirm` | Confirm or reject low-confidence match | Admin / Operator |
| `DELETE` | `/api/face/{student_id}` | Delete biometric embeddings and revoke consent | Admin / Operator |

## Attendance, Analytics, Reports & Settings
| Method | Endpoint | Description | Auth |
| --- | --- | --- | --- |
| `GET` | `/api/attendance` | Filterable attendance records | Bearer JWT |
| `POST` | `/api/attendance/mark` | Manual attendance entry (audit logged) | Admin / Operator |
| `PUT` | `/api/attendance/{id}` | Admin-authorized attendance correction with reason | Admin |
| `GET` | `/api/attendance/student/{student_id}` | Individual student attendance history | Bearer JWT |
| `GET` | `/api/attendance/summary` | Daily attendance summary | Bearer JWT |
| `GET` | `/api/analytics/dashboard` | Executive dashboard KPIs, trends, alerts, system status | Bearer JWT |
| `GET` | `/api/analytics/weekly` | Weekly attendance trend points | Bearer JWT |
| `GET` | `/api/analytics/monthly` | Monthly attendance trend points | Bearer JWT |
| `GET` | `/api/analytics/departments` | Department-wise attendance rates | Bearer JWT |
| `GET` | `/api/reports/csv` | Export filtered attendance as CSV | Bearer JWT |
| `GET` | `/api/reports/excel` | Export filtered attendance as `.xlsx` | Bearer JWT |
| `GET` | `/api/reports/pdf` | Export filtered attendance as PDF | Bearer JWT |
| `GET` | `/api/settings` | Retrieve system recognition & retention settings | Bearer JWT |
| `PUT` | `/api/settings` | Update system settings (audit logged) | Admin |
| `GET` | `/api/audit-logs` | Retrieve immutable security audit logs | Admin |
