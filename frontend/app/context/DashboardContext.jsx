/**
 * @file DashboardContext.js
 * @description
 *   React Context and Provider for managing dashboard state in the admin panel.
 *   Exposes dashboard view type, grade/exam selection, chart period, date filters,
 *   and triggers for re-filtering data, to any component in the context tree.
 *
 * Usage:
 *   - Wrap your dashboard routes/pages with <DashboardProvider>.
 *   - Access state and setters with the useDashboard() hook.
 *
 * Context State:
 *   - viewType: Current dashboard section/view ('questions', 'grades', 'competitive', etc).
 *   - selectedGrade: Selected grade value for filtering.
 *   - selectedExam: Selected exam value for filtering.
 *   - chartPeriod: Time period for chart display ('weekly', etc).
 *   - startDate, endDate: Date range for filtering stats/charts.
 *   - filterTrigger: Integer incremented to signal a filter update (useful for useEffect deps).
 *
 * Context Actions:
 *   - setViewType, setSelectedGrade, setSelectedExam, setChartPeriod, setStartDate, setEndDate
 *   - handleGradeSelect(grade): Switches to grade view and sets selectedGrade.
 *   - handleExamSelect(exam): Switches to competitive view and sets selectedExam.
 *   - triggerFilter(): Increments filterTrigger to force re-filtering downstream.
 *
 * Example:
 *   const {
 *     viewType, selectedGrade, setSelectedGrade, chartPeriod, setChartPeriod,
 *     startDate, setStartDate, endDate, setEndDate, filterTrigger, triggerFilter
 *   } = useDashboard();
 */

"use client";
import React, { createContext, useContext, useState } from 'react';

const DashboardContext = createContext();
/**
 * DashboardProvider component to wrap dashboard-related pages/components.
 * Provides dashboard state and actions to all consumers via context.
 *
 * @param {Object} props
 * @param {React.ReactNode} props.children
 * @returns {JSX.Element}
 */
export function DashboardProvider({ children }) {
  const [viewType, setViewType] = useState('questions');
  const [selectedGrade, setSelectedGrade] = useState('');
  const [selectedExam, setSelectedExam] = useState('');
  const [chartPeriod, setChartPeriod] = useState('weekly');
  const [filterTrigger, setFilterTrigger] = useState(0);
  /**
   * Call this to signal that a filter update should be triggered.
   * Useful as a dependency in useEffects or to force reload of filtered data.
   */
  const triggerFilter = () => {
    setFilterTrigger(prev => prev + 1);
  };

  
  //  Add date filter state
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  /**
   * Handles grade selection, switches view to 'grades' and sets grade.
   * @param {string} grade - The selected grade.
   */
  const handleGradeSelect = (grade) => {
    setViewType('grades');
    setSelectedGrade(grade);
    setSelectedExam('');
  };
  /**
   * Handles exam selection, switches view to 'competitive' and sets exam.
   * @param {string} exam - The selected exam.
   */
  const handleExamSelect = (exam) => {
    setViewType('competitive');
    setSelectedExam(exam);
    setSelectedGrade('');
  };

  const value = {
    viewType,
    setViewType,
    selectedGrade,
    setSelectedGrade,
    selectedExam,
    setSelectedExam,
    chartPeriod,
    setChartPeriod,
    handleGradeSelect,
    handleExamSelect,
    
    // ✅ Add these to the context
    startDate,
    setStartDate,
    endDate,
    setEndDate,
    filterTrigger,
    triggerFilter,
  };

  return (
    <DashboardContext.Provider value={value}>
      {children}
    </DashboardContext.Provider>
  );
}
/**
 * Custom hook for consuming dashboard context.
 * Throws if used outside a DashboardProvider.
 * @returns {object} Dashboard context value.
 */
export function useDashboard() {
  const context = useContext(DashboardContext);
  if (context === undefined) {
    throw new Error('useDashboard must be used within a DashboardProvider');
  }
  return context;
}