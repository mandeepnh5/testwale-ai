/**
 * @file test-preview/page.js
 * @description
 *   Next.js client-side page for previewing a test before it is taken.
 *   Uses Suspense to show a fallback while TestPreview loads asynchronously.
 *
 * Components:
 *   - TestPreview: UI for previewing a test, imported from the TestAtoZ module.
 *
 * Usage:
 *   - Rendered as /test-preview route.
 *   - Suspense fallback displays "Loading..." until TestPreview is rendered.
 */
"use client"
import React, { Suspense } from 'react';
import TestPreview from '@/app/pages/TestAtoZ/TestPreview';
/**
 * TestPreviewPage - Renders a preview of the test with a loading fallback.
 * @returns {JSX.Element}
 */
export default function LoginPage() {
  return (
    <main>
      <Suspense fallback={<div>Loading...</div>}>
    <TestPreview />
      </Suspense>
    </main>
  );
} 