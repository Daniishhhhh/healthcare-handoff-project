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

export type Severity = 'STABLE' | 'WATCHER' | 'UNSTABLE'
export type AllergyStatus = 'UNKNOWN' | 'NONE_KNOWN' | 'HAS_ALLERGIES'
export type MedicationAction = 'START' | 'STOP' | 'INCREASE' | 'DECREASE' | 'HOLD'
export type AllergySeverity = 'MILD' | 'MODERATE' | 'SEVERE'
export type TransferState = 'NONE' | 'PROPOSED' | 'ACCEPTED' | 'DECLINED' | 'QUERIED'
export type Decision = 'ACCEPT' | 'DECLINE' | 'QUERY'
export type CheckStatus = 'OPEN' | 'PASSED' | 'FAILED' | 'VOID' | 'CONSUMED'

export interface MedicationPayload {
  drug: string
  action: MedicationAction
  dose?: string
  route?: string
  frequency?: string
  reason?: string
}

export interface AllergyPayload {
  substance: string
  reaction?: string
  severity?: AllergySeverity
}

export interface ContingencyPayload {
  condition: string
  action: string
}

export type NewFact =
  | { kind: 'MEDICATION'; payload: MedicationPayload }
  | { kind: 'ALLERGY'; payload: AllergyPayload }
  | { kind: 'CONTINGENCY'; payload: ContingencyPayload }

export type Fact = NewFact & { id: string }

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
  created_by: string
  created_at: string
  updated_at: string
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
  illness_severity: Severity | null
  allergy_status: AllergyStatus
  facts: Fact[]
  responsible_id: string
  responsible_email: string | null
  content_version: number
  acknowledged_warnings: AcknowledgedWarning[]
  check: CheckSummary
  override: Override | null
  /** The latest return, while the handoff is a draft again. */
  returned?: Returned | null
  /** The latest escalation, while it is open. */
  escalation?: Escalation | null
}

export interface Returned {
  reason: string
  at: string
  by_email: string | null
}

export interface Escalation {
  reason: string
  action_taken: string | null
  at: string
  by_email: string | null
}

export interface AcknowledgedWarning {
  code: string
  field: string
  reason: string
  user_id: string
  at: string
}

export interface CheckSummary {
  open_check_id: string | null
  passed: boolean
  failed_count: number
  void_count: number
  attempts_left: number
}

export interface Override {
  reason: string
  at: string
  skipped: string[]
}

/** All a receiver may see of a handoff while their check on it is open. */
export interface LockedHandoff {
  id: string
  patient_name: string | null
  status: string
  locked: true
  check_id: string
}

export type HandoffEntry = Handoff | LockedHandoff

export const isLocked = (entry: object): entry is LockedHandoff =>
  'locked' in entry && entry.locked === true

export interface CreateHandoffRequest {
  patient_id: string
  assigned_to: string
  priority: Priority
  diagnosis_summary: string
  follow_up_deadline: string
  pending_tests?: string
  medication_changes?: string
  additional_notes?: string
  illness_severity?: Severity
  allergy_status?: AllergyStatus
  facts?: NewFact[]
}

export interface UpdateHandoffRequest {
  expected_version: number
  assigned_to?: string
  priority?: Priority
  diagnosis_summary?: string
  follow_up_deadline?: string
  pending_tests?: string | null
  medication_changes?: string | null
  additional_notes?: string | null
  illness_severity?: Severity
  allergy_status?: AllergyStatus
  facts?: NewFact[]
}

export interface HandoffItem {
  id: string
  handoff_id: string
  title: string
  description: string | null
  item_type: ItemType
  owner_id: string
  owner_email: string | null
  proposed_to: string | null
  transfer_state: TransferState
  pending_decision: Decision | null
  transfer_note: string | null
  reply_note: string | null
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
  due_date?: string
}

export interface MyTask extends HandoffItem {
  patient_name: string | null
}

export interface MyTasks {
  owned: (MyTask | LockedHandoff)[]
  proposed: (MyTask | LockedHandoff)[]
}

export interface Finding {
  code: string
  level: 'BLOCK' | 'WARN'
  field: string
  message: string
  fix: string
}

export interface ReadinessCheck {
  handoff_id: string
  is_ready: boolean
  blocks: Finding[]
  warnings: Finding[]
  checked_at: string
}

export interface Acknowledgement {
  code: string
  field: string
  reason: string
}

export interface CheckQuestion {
  id: string
  prompt: string
  is_follow_up: boolean
  options: { id: string; text: string }[]
}

export interface Check {
  id: string
  handoff_id: string
  status: CheckStatus
  asked: number
  budget: number
  question: CheckQuestion | null
}

export interface CheckAnswer {
  correct: boolean
  source_line: string | null
  check: Check
}

export interface MissedFacts {
  total_checks: number
  by_kind: { kind: string; field: string; asked: number; missed: number }[]
}

export interface Toast {
  id: string
  type: 'success' | 'error' | 'warning' | 'info'
  message: string
}
