// Types for the shapes in docs/API_CONTRACT.md.

export type Role = 'intern' | 'nurse' | 'doctor' | 'admin'
export type HandoffStatus = 'DRAFT' | 'PENDING_REVIEW' | 'ACCEPTED' | 'COMPLETED' | 'ESCALATED'
export type Priority = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
export type ItemType =
  | 'LAB_TEST'
  | 'MEDICATION'
  | 'FOLLOW_UP'
  | 'MONITORING'
  | 'CONSULTATION'
  | 'OTHER'
export type ItemStatus = 'OPEN' | 'IN_PROGRESS' | 'COMPLETED'

export interface Page<T> {
  total: number
  limit: number
  offset: number
  items: T[]
}

export interface User {
  id: string
  email: string
  role: Role
  is_active: boolean
  created_at: string
}

export type UserSummary = Pick<User, 'id' | 'email' | 'role'>

export interface LoginRequest {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface SignupRequest {
  email: string
  password: string
  role: 'intern' | 'nurse'
}

export interface Patient {
  id: string
  mrn: string
  name: string
  date_of_birth: string | null
  created_at: string
}

export interface CreatePatientRequest {
  mrn: string
  name: string
  date_of_birth?: string
}

export interface Handoff {
  id: string
  patient_id: string
  patient_name: string | null
  created_by: string
  created_by_email: string | null
  assigned_to: string
  assigned_to_email: string | null
  status: HandoffStatus
  priority: Priority
  is_ready: boolean
  diagnosis_summary: string
  pending_tests: string | null
  medication_changes: string | null
  follow_up_deadline: string | null
  additional_notes: string | null
  version: number
  created_at: string
  updated_at: string
  accepted_at: string | null
  completed_at: string | null
}

export interface CreateHandoffRequest {
  patient_id: string
  assigned_to: string
  priority: Priority
  diagnosis_summary: string
  follow_up_deadline: string
  pending_tests?: string
  medication_changes?: string
  additional_notes?: string
}

export type UpdateHandoffRequest = Partial<Omit<CreateHandoffRequest, 'patient_id'>> & {
  expected_version: number
}

export interface HandoffItem {
  id: string
  handoff_id: string
  title: string
  description: string | null
  item_type: ItemType
  assigned_to: string | null
  assigned_to_email: string | null
  due_date: string | null
  status: ItemStatus
  version: number
  created_at: string
  updated_at: string
  completed_at: string | null
}

export interface ItemCollection {
  handoff_id: string
  item_count: number
  items: HandoffItem[]
}

export interface CreateItemRequest {
  title: string
  description?: string
  item_type: ItemType
  assigned_to: string
  due_date?: string
}

// The contract does not fix the shape of a readiness finding, so accept both.
export type Finding = string | { message: string }

export interface ReadinessCheck {
  is_ready: boolean
  failures: Finding[]
  warnings?: Finding[]
}

export interface Toast {
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  message: string
}
