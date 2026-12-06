/**
 * @file TopPerformers.jsx
 * @description
 *   React component that displays a table of top performers for the selected exam.
 *   Fetches top performers from the backend based on the selected exam in DashboardContext.
 *   Shows loading, empty, and data states.
 *
 * Features:
 *   - Fetches top 5 performers (defaulting to "JEE Mains" if none selected)
 *   - Displays: Student Name, Date of Test, Total Marks, Exam
 *   - Shows loading and "no data" states
 *   - Uses DashboardContext for selectedExam
 *
 * Usage:
 *   - Place in dashboard/analytics or reporting page to show top students.
 */
"use client"
import React, { useEffect, useState } from "react";
import axios from "axios";
import { useDashboard } from "../../../context/DashboardContext";

const TopPerformers = () => {
  const { selectedExam } = useDashboard(); // assuming 'selectedExam' exists
  const [performers, setPerformers] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchPerformers = async (exam) => {
    try {
      setLoading(true);
      const response = await axios.post(`/api/proxy/api/top-performers-by-exam`, {
        exam: exam || "JEE Mains",
        limit: 5,
      });
      setPerformers(response.data.performers || []);
    } catch (error) {
      console.error("Error fetching performers:", error);
      setPerformers([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPerformers(selectedExam);
  }, [selectedExam]);

  return (
    <section className="bg-white rounded-lg p-6 shadow-sm">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-lg font-semibold text-gray-800">
          Top Performers - {selectedExam || "JEE Mains"}
        </h3>
      </div>

      <div className="overflow-x-auto">
        {loading ? (
          <div className="text-center text-gray-400 py-8">Loading...</div>
        ) : performers.length > 0 ? (
          <table className="w-full">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="text-left py-3 px-4 font-medium text-gray-600">Student Name</th>
                <th className="text-left py-3 px-4 font-medium text-gray-600">Date of Test</th>
                <th className="text-left py-3 px-4 font-medium text-gray-600">Total Marks Obtained</th>
                <th className="text-left py-3 px-4 font-medium text-gray-600">Exam</th>
              </tr>
            </thead>
            <tbody>
              {performers.map((p, i) => (
                <tr key={i} className="border-b border-gray-100 hover:bg-gray-50">
                  <td className="py-3 px-4">
                    <div className="flex items-center">
                      <div className="w-8 h-8 bg-purple-100 rounded-full flex items-center justify-center mr-3">
                        <span className="text-purple-600 font-medium text-sm">{p.name[0]}</span>
                      </div>
                      <span className="font-medium text-gray-800">{p.name}</span>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-gray-600">{p.date}</td>
                  <td className="py-3 px-4 text-gray-800 font-medium">{p.marks}</td>
                  <td className="py-3 px-4">
                    <span className="px-2 py-1 bg-purple-100 text-purple-800 rounded-full text-sm font-medium">
                      {p.exam}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="text-center py-8 text-gray-500">
            No data available for {selectedExam || "JEE Mains"}.
          </div>
        )}
      </div>
    </section>
  );
};

export default TopPerformers;
