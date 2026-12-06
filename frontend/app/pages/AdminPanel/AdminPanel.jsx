/**
 * @file AdminPanel.jsx
 * @description
 *   Main component for the admin/mentor panel in the dashboard.
 *   Checks user authentication and role before rendering, ensuring only mentors can access the admin area.
 *   Renders navigation, sidebar, main content, and footer upon successful authorization.
 *
 * Features:
 *   - On mount, checks if the user is logged in and retrieves their role from the backend using a Firebase ID token.
 *   - Redirects to /unauthorized if not logged in or if not a mentor.
 *   - Redirects to /login on API/network error.
 *   - Shows a loading state while permissions are being checked.
 *   - If authorized, renders Navbar2, Sidebar2, MainContent2, and Footer components.
 *
 * Usage:
 *   Typically used as the main component for the /admin-panel route.
 */
"use client";
import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import axios from "axios";
import Navbar2 from "../components/Navbar2";
import Sidebar2 from "../components/SideBar2";
import MainContent2 from "../components/MainContent2";
import Footer from "../components/Footer";
import { getAuth } from "firebase/auth";
/**
 * AdminPanel
 *
 * Validates user authentication and role before rendering admin panel UI.
 * Redirects unauthorized users to appropriate pages.
 *
 * @returns {JSX.Element}
 */
const AdminPanel = () => {
  const [authorized, setAuthorized] = useState(null);
  const router = useRouter();

  useEffect(() => {
    const checkUserRole = async () => {
      const auth = getAuth();
      const user = auth.currentUser;
      if (!user) {
        router.push("/unauthorized"); // redirect if not logged in
        return;
      }

      const token = await user.getIdToken(); // assuming token is stored here

      if (!token) {
        router.push("/unauthorized"); // redirect if not logged in
        return;
      }

      try {
        const response = await axios.post(
          `/api/proxy/auth/user_role`,
          {}, // No body needed, just token in headers
          {
            headers: {
              Authorization: `Bearer ${token}`,
            },
          }
        );

        const role = response.data.role;
        if (role === "mentor") {
          setAuthorized(true); // allow access
        } else {
          router.push("/unauthorized"); // redirect non-admin
        }
      } catch (err) {
        console.error("Error fetching role:", err);
        router.push("/login"); // fallback redirect
      }
    };

    checkUserRole();
  }, [router]);

  if (authorized === null) {
    return (
      <div className="flex items-center justify-center h-screen">
        <p className="text-lg font-semibold text-gray-700">Checking permissions...</p>
      </div>
    );
  }

  return (
    <div className="bg-white flex flex-col min-h-screen">
      <Navbar2 />
      <div className="flex flex-col md:flex-row flex-grow">
        <Sidebar2 />
        <MainContent2 />
      </div>
      <Footer />
    </div>
  );
};

export default AdminPanel;
