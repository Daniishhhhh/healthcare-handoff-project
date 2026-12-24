import React from 'react'
import { Navbar } from './Navbar'

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <>
    <Navbar />
    <main className="mx-auto max-w-4xl px-4 py-8">{children}</main>
  </>
)
