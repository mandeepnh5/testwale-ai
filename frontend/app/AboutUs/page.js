/**
 * @file AboutUs/page.js
 * @description Next.js client-side page for the "About Us" route.
 *
 * This page renders the About component, which displays information about the organization or product.
 * It uses the Next.js App Router architecture, and is intended to be rendered on the client side.
 *
 * Components:
 *   - About: The main about-page content, imported from ../pages/regular/About.
 *
 * Usage:
 *   This page is automatically served at the /AboutUs route.
 */
"use client"
import React from 'react';
import About from '../pages/regular/About';

/**
 * AboutUsPage
 * 
 * Renders the About page within a <main> element.
 * 
 * @returns {JSX.Element} The rendered About page.
 */

export default function SignUpPage() {
  return (
    <main>
      <About />
    </main>
  );
}