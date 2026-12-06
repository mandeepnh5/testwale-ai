/**
 * @file dashboard/page.js
 * @description
 *   Next.js client-side page for the main user dashboard.
 *   Uses a ProtectedRoute to guard the Dashboard component, ensuring only authenticated users can access it.
 *
 * Components:
 *   - Dashboard: Main dashboard interface with user stats and controls.
 *   - ProtectedRoute: Higher-order component that restricts access to authenticated users.
 *
 * Usage:
 *   - Rendered as /dashboard route.
 *   - Only accessible to logged-in users.
 */
"use client"
import React from 'react';
import Dashboard from '../pages/dashboard/Dashboard';
import ProtectedRoute from '../pages/components/ProtectedRoute';
/**
 * DashboardPage - Renders the protected dashboard for authenticated users.
 * @returns {JSX.Element}
 */
export default function LoginPage() {
  return (
    <ProtectedRoute>
      <main>
        <Dashboard />
      </main>
    </ProtectedRoute>
  );
} 