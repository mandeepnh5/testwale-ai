/**
 * LandingPage.jsx
 *
 * The main landing page of the application.
 * 
 * Features:
 * - Renders the top-level landing page with a structured layout.
 * - Includes the following sections in order: Navbar, LaunchPage (hero/banner), Everything (feature highlights), Steps (onboarding guide), Testimonials (social proof), and Footer.
 * - All sections are centered and constrained within a max width for large screens.
 *
 * Usage:
 * Use <LandingPage /> as the main component for the root or "/" route to introduce your app to new users.
 */
import React from "react";
import Everything from "../components/Everything";
import Testimonials from "../components/Testimonials";
import LaunchPage from "../components/LaunchPage";
import Steps from "../components/Steps";
import Footer from "../components/Footer";
import Navbar from "../components/Navbar";

function LandingPage() {
  return (
    <div className="bg-white flex flex-row justify-center w-full">
      <div className="bg-white w-full max-w-[1440px]">
        <Navbar />
        <LaunchPage />
        <Everything />
        <Steps />
        <Testimonials />
        <Footer />
      </div>
    </div>
  );
};

export default LandingPage; 