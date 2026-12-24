import React from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { LogOut, Home, Users, ClipboardList, ListChecks, BarChart3 } from 'lucide-react'
import { useAuth } from '../../hooks/useAuth'

const links = [
  { to: '/', label: 'Dashboard', icon: Home },
  { to: '/patients', label: 'Patients', icon: Users },
  { to: '/handoffs', label: 'Handoffs', icon: ClipboardList },
  { to: '/tasks', label: 'My tasks', icon: ListChecks },
  { to: '/missed-facts', label: 'Missed facts', icon: BarChart3 },
]

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  if (!user) return null

  return (
    <nav aria-label="Main" className="bg-white shadow-md sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 xl:px-8 py-4 flex flex-wrap items-center justify-between gap-4">
        <Link to="/" className="flex items-center gap-2">
          <ClipboardList className="text-blue-600" size={32} aria-hidden="true" />
          <span className="text-2xl font-bold text-blue-600">HandoffPro</span>
        </Link>

        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 whitespace-nowrap">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-1 hover:text-blue-600 ${
                  isActive ? 'text-blue-700 font-semibold underline' : 'text-gray-700'
                }`
              }
            >
              <Icon size={20} aria-hidden="true" /> {label}
            </NavLink>
          ))}
        </div>

        <div className="flex min-w-0 items-center gap-3">
          {/* A long address is cut short rather than pushing Logout off the row. */}
          <span className="flex min-w-0 items-center gap-2 text-sm text-gray-700">
            <span className="max-w-56 truncate" title={user.email}>
              {user.email}
            </span>
            <span className="badge-info">{user.role}</span>
          </span>
          <button
            type="button"
            onClick={handleLogout}
            className="flex shrink-0 items-center gap-1 text-red-600 hover:text-red-700"
          >
            <LogOut size={20} aria-hidden="true" /> Logout
          </button>
        </div>
      </div>
    </nav>
  )
}
