/**
 * @file dashboard/generate-test/page.js
 * @description
 *   Next.js client-side page for the "Generate Test" functionality in the dashboard.
 *   Wraps the GeneratingTest component in a <Suspense> boundary for async loading support.
 *
 * Components:
 *   - GeneratingTest: Main interface for generating a test, imported from the TestAtoZ module.
 *
 * Usage:
 *   - Rendered as /dashboard/generate-test route.
 *   - Suspense fallback displays "Loading..." until the GeneratingTest component is ready.
 */
"use client"
import React, { Suspense } from 'react';
import GeneratingTest from '@/app/pages/TestAtoZ/GenerateTest';
/**
 * GenerateTestPage - Renders the test generation interface with a loading state.
 * @returns {JSX.Element}
 */
export default function LoginPage() {
  return (
    <main>
      <Suspense fallback={<div>Loading...</div>}>
      <GeneratingTest />
      </Suspense>
    </main>
  );
} 