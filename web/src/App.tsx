import React, { Fragment } from 'react'
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import { ToastContainer } from './components/common/Toast'
import { useAuth } from './hooks/useAuth'
import { useToast } from './hooks/useToast'

import { LoginPage } from './pages/LoginPage'
import { SignupPage } from './pages/SignupPage'
import { CheckPage } from './pages/CheckPage'
import { DashboardPage } from './pages/DashboardPage'
import { PatientsPage } from './pages/PatientsPage'
import { HandoffsPage } from './pages/HandoffsPage'
import { HandoffDetailPage } from './pages/HandoffDetailPage'
import { HandoffEditorPage } from './pages/HandoffEditorPage'
import { MissedFactsPage } from './pages/MissedFactsPage'
import { MyTasksPage } from './pages/MyTasksPage'
import { NotFoundPage } from './pages/NotFoundPage'

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuth()
  // Keyed by user: nothing loaded or typed by one user survives into another's.
  return user ? <Fragment key={user.id}>{children}</Fragment> : <Navigate to="/login" replace />
}

const AppContent: React.FC = () => {
  const { toasts, removeToast } = useToast()

  return (
    <>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />

        <Route
          path="/"
          element={
            <ProtectedRoute>
              <DashboardPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/patients"
          element={
            <ProtectedRoute>
              <PatientsPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/handoffs"
          element={
            <ProtectedRoute>
              <HandoffsPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/handoffs/new"
          element={
            <ProtectedRoute>
              <HandoffEditorPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/handoffs/:id/edit"
          element={
            <ProtectedRoute>
              <HandoffEditorPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/handoffs/:id"
          element={
            <ProtectedRoute>
              <HandoffDetailPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/checks/:id"
          element={
            <ProtectedRoute>
              <CheckPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/tasks"
          element={
            <ProtectedRoute>
              <MyTasksPage />
            </ProtectedRoute>
          }
        />

        <Route
          path="/missed-facts"
          element={
            <ProtectedRoute>
              <MissedFactsPage />
            </ProtectedRoute>
          }
        />

        <Route path="*" element={<NotFoundPage />} />
      </Routes>

      <footer className="mt-8 border-t px-4 py-4 text-center text-sm text-gray-700">
        Research prototype. Synthetic data only. Not for clinical use.
      </footer>

      <ToastContainer toasts={toasts} removeToast={removeToast} />
    </>
  )
}

export const App: React.FC = () => {
  return (
    <Router>
      <AuthProvider>
        <ToastProvider>
          <AppContent />
        </ToastProvider>
      </AuthProvider>
    </Router>
  )
}