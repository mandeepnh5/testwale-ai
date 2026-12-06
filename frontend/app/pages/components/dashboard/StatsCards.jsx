/**
 * @file StatsCards.jsx
 * @description
 *   Dashboard stat cards component showing total users and total tests.
 *   Fetches stats filtered by grade or exam, and optionally by date range.
 *   Refetches data on grade/exam change or when filtered by date via filterTrigger.
 *
 * Features:
 *   - Displays total users and total tests with icons.
 *   - Uses DashboardContext for selection/filter state.
 *   - Shows loading and error states.
 *   - Triggers data fetch on grade/exam change or filter button click.
 *
 * Usage:
 *   - Place in dashboard summary/analytics area.
 *   - Requires DashboardProvider higher up in the component tree.
 */

"use client";
import React, { useEffect, useState } from "react";
import { FiUsers, FiFileText } from "react-icons/fi";
import { useDashboard } from "../../../context/DashboardContext"; // adjust path if needed

const StatsCards = () => {
  const [stats, setStats] = useState({ total_users: 0, total_tests: 0 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  // Context: grade/exam selection, date filter, and filter trigger
  const { selectedGrade, selectedExam, startDate,endDate, filterTrigger } = useDashboard(); // ✅ FIXED
  // Fetch stats from API based on current filters
  const fetchStats = () => {
    setLoading(true);

    const queryParams = new URLSearchParams();

    if (selectedGrade && selectedGrade !== "All Grades") {
      queryParams.append("category", selectedGrade);
    } else if (selectedExam && selectedExam !== "All Exams") {
      queryParams.append("category", selectedExam);
    }

    // Only include date filters if set
    if (startDate && endDate) {
      queryParams.append("start_date", startDate);
      queryParams.append("end_date", endDate);
    }

    fetch(`/api/proxy/api/stats?${queryParams.toString()}`)
      .then((res) => {
        if (!res.ok) throw new Error("Network error");
        return res.json();
      })
      .then((data) => {
        setStats(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
        setError("Failed to fetch stats.");
        setLoading(false);
      });
  };

  
  // Refetch on grade/exam change
  useEffect(() => {
    fetchStats();
  }, [selectedGrade, selectedExam]);
  // Refetch when filter button is clicked (filterTrigger changes)
  useEffect(() => {
    if (startDate && endDate) {
      fetchStats(); // Trigger only when button is clicked
    }
  }, [filterTrigger]);
  
  // 🔁 refetch on filter change

  if (error) return <div>{error}</div>;
  if (loading) return <div>Loading...</div>;

  return (
    <section className="grid grid-cols-1 md:grid-cols-2 gap-6">
      <div className="bg-white rounded-lg p-8 shadow-sm flex items-center justify-center">
        <div className="flex flex-col items-center text-center">
          <div className="bg-blue-500 p-4 rounded-lg mb-4">
            <FiUsers className="w-10 h-10 text-white" />
          </div>
          <h3 className="text-4xl font-bold text-gray-800 mb-2">
            {stats.total_users ?? "N/A"}
          </h3>
          <p className="text-lg text-gray-600">Total Users</p>
        </div>
      </div>
      <div className="bg-white rounded-lg p-8 shadow-sm flex items-center justify-center">
        <div className="flex flex-col items-center text-center">
          <div className="bg-green-500 p-4 rounded-lg mb-4">
            <FiFileText className="w-10 h-10 text-white" />
          </div>
          <h3 className="text-4xl font-bold text-gray-800 mb-2">
            {stats.total_tests ?? "N/A"}
          </h3>
          <p className="text-lg text-gray-600">Total Tests</p>
        </div>
      </div>
    </section>
  );
};

export default StatsCards;