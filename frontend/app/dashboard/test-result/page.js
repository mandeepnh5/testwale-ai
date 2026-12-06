/**
 * @file test-result/page.js
 * @description
 *   Next.js client-side page for showing test results.
 *
 * Components:
 *   - TestResult: Displays the outcome and statistics of a completed test.
 *
 * Usage:
 *   - Rendered as /test-result route.
 */
"use client"
import React from 'react';
import TestResult from '@/app/pages/TestAtoZ/TestResult';
/**
 * TestResultPage - Renders the results of a completed test.
 * @returns {JSX.Element}
 */
export default function LoginPage() {
  return (
    <main>
      <TestResult />
    </main>
  );
} 