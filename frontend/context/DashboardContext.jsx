/**
 * dashboardContent.jsx
 *
 * Provides a React context and provider for dashboard state management,
 * including grade/exam selection, date range, and chart period.
 * 
 * Features:
 * - Context (`DashboardContext`) for dashboard state.
 * - Provider (`DashboardProvider`) for wrapping components that need dashboard state.
 * - Hook (`useDashboard`) for convenient access to context values and setters.
 * 
 * Dashboard state includes:
 * - viewType: "grades" or "competitive" (string)
 * - selectedGrade: grade selected by user (string)
 * - selectedExam: exam selected by user (string)
 * - startDate, endDate: date filter (string)
 * - chartPeriod: time period for charts (e.g., "weekly")
 * 
 * Usage:
 *   <DashboardProvider>
 *     ...children...
 *   </DashboardProvider>
 *   const {viewType, selectedGrade, handleGradeSelect, ...} = useDashboard();
 */
import React, { createContext, useContext, useState } from 'react';

const DashboardContext = createContext();

export const DashboardProvider = ({ children }) => {
  // View type (grades or competitive)
  const [viewType, setViewType] = useState('grades');
  
  // Selected grade or exam
  const [selectedGrade, setSelectedGrade] = useState('');
  const [selectedExam, setSelectedExam] = useState('');
  
  // Date filter
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  
  // Period for charts
  const [chartPeriod, setChartPeriod] = useState('weekly');

  const handleGradeSelect = (grade) => {
    setViewType('grades');
    setSelectedGrade(grade);
    setSelectedExam('');
  };

  const handleExamSelect = (exam) => {
    setViewType('competitive');
    setSelectedExam(exam);
    setSelectedGrade('');
  };

  const value = {
    viewType,
    selectedGrade,
    selectedExam,
    startDate,
    endDate,
    chartPeriod,
    setStartDate,
    setEndDate,
    setChartPeriod,
    handleGradeSelect,
    handleExamSelect
  };

  return (
    <DashboardContext.Provider value={value}>
      {children}
    </DashboardContext.Provider>
  );
};

export const useDashboard = () => {
  const context = useContext(DashboardContext);
  if (!context) {
    throw new Error('useDashboard must be used within a DashboardProvider');
  }
  return {
    ...context,
    setViewType: context.setViewType,
    setSelectedGrade: context.setSelectedGrade,
    setSelectedExam: context.setSelectedExam,
    setStartDate: context.setStartDate,
    setEndDate: context.setEndDate,
    setChartPeriod: context.setChartPeriod,
  };
};