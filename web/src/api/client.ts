import axios from 'axios'
import type {
  CreateHandoffRequest,
  CreateItemRequest,
  CreatePatientRequest,
  Handoff,
  HandoffItem,
  HandoffStatus,
  ItemCollection,
  ItemStatus,
  LoginRequest,
  LoginResponse,
  Page,
  Patient,
  ReadinessCheck,
  SignupRequest,
  UpdateHandoffRequest,
  User,
  UserSummary,
} from '../types'
import { clearSession, getToken } from './session'

const http = axios.create({ baseURL: '/api' })

http.interceptors.request.use((config) => {
  const token = getToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

http.interceptors.response.use(
  (response) => response,
  (error) => {
    // A 401 from the login form is a wrong password, not an expired session.
    if (error.response?.status === 401 && error.config?.url !== '/auth/login') {
      clearSession()
      window.location.assign('/login')
    }
    return Promise.reject(error)
  },
)

const get = <T>(url: string, params?: object) =>
  http.get<T>(url, { params }).then((res) => res.data)
const post = <T>(url: string, body: object = {}) => http.post<T>(url, body).then((res) => res.data)
const patch = <T>(url: string, body: object) => http.patch<T>(url, body).then((res) => res.data)

interface Paging {
  limit?: number
  offset?: number
}

// The version the user was looking at; the server refuses the write if it moved on.
const at = (version: number) => ({ expected_version: version })

export const api = {
  login: (data: LoginRequest) => post<LoginResponse>('/auth/login', data),
  signup: (data: SignupRequest) => post<User>('/auth/signup', data),
  me: () => get<User>('/auth/me'),
  listUsers: (params: Paging & { q?: string }) => get<Page<UserSummary>>('/users', params),

  listPatients: (params: Paging) => get<Page<Patient>>('/patients', params),
  createPatient: (data: CreatePatientRequest) => post<Patient>('/patients', data),

  listHandoffs: (params: Paging & { status?: HandoffStatus }) =>
    get<Page<Handoff>>('/handoffs', params),
  getHandoff: (id: string) => get<Handoff>(`/handoffs/${id}`),
  createHandoff: (data: CreateHandoffRequest) => post<Handoff>('/handoffs', data),
  updateHandoff: (id: string, data: UpdateHandoffRequest) =>
    patch<Handoff>(`/handoffs/${id}`, data),
  checkReadiness: (id: string) => post<ReadinessCheck>(`/handoffs/${id}/readiness-check`),
  submit: (id: string, version: number) => post(`/handoffs/${id}/submit`, at(version)),
  accept: (id: string, version: number) => post(`/handoffs/${id}/accept`, at(version)),
  complete: (id: string, version: number) => post(`/handoffs/${id}/complete`, at(version)),
  escalate: (id: string, reason: string, version: number) =>
    post(`/handoffs/${id}/escalate`, { reason, ...at(version) }),
  resolveEscalation: (id: string, actionTaken: string, version: number) =>
    post(`/handoffs/${id}/resolve-escalation`, { action_taken: actionTaken, ...at(version) }),

  listItems: (handoffId: string) => get<ItemCollection>(`/handoffs/${handoffId}/items`),
  addItem: (handoffId: string, data: CreateItemRequest) =>
    post<HandoffItem>(`/handoffs/${handoffId}/items`, data),
  updateItemStatus: (handoffId: string, itemId: string, status: ItemStatus, version: number) =>
    patch<HandoffItem>(`/handoffs/${handoffId}/items/${itemId}`, { status, ...at(version) }),
}
