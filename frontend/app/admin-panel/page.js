/**
 * @file admin-panel/page.js
 * @description Next.js client-side page for the admin dashboard panel.
 *
 * This page wraps the AdminPanel component in a DashboardProvider context,
 * enabling context-based state management for the dashboard UI.
 * It is intended to be rendered on the client side and uses the Next.js App Router structure.
 *
 * Components:
 *   - AdminPanel: The main admin dashboard UI, imported from ../pages/AdminPanel/AdminPanel.
 *   - DashboardProvider: Context provider for dashboard state, imported from ../context/DashboardContext.
 *
 * Usage:
 *   This page is automatically served at the /admin-panel route.
 */
"use client"
import React from 'react';
import AdminPanel from '../pages/AdminPanel/AdminPanel';
import { DashboardProvider } from '../context/DashboardContext';

/**
 * AdminPanelPage
 *
 * Renders the admin dashboard wrapped in the DashboardProvider context.
 *
 * @returns {JSX.Element} The rendered admin dashboard page.
 */

export default function SignUpPage() {
  return (
    <main>
      <DashboardProvider>
        <AdminPanel />
      </DashboardProvider>
    </main>
  );
}