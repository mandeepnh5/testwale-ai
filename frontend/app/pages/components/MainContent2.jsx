/**
 * MainContent2.jsx
 *
 * This component renders the main dashboard layout for administrative or teacher users.
 * It aggregates and displays several dashboard sections, such as a welcome banner,
 * filters for data, key statistics, interactive charts, a list of top performers,
 * and a section for adding new questions.
 *
 * Features:
 * - Responsive two-column layout for welcome and filter sections at the top.
 * - Displays overall statistics via StatsCards.
 * - Shows charts for data visualization (e.g., student progress, test analytics).
 * - Lists top performers in a summary table or card view.
 * - Provides an interface to add new questions to the system.
 *
 * Children Components:
 * - WelcomeSection: Banner or greeting for the admin/teacher.
 * - FilterSection: Tools for filtering dashboard data.
 * - StatsCards: Key metrics and summary statistics.
 * - ChartsSection: Data visualization (e.g., progress, usage).
 * - TopPerformers: Highlights best performing students.
 * - AddQuestionSection: Form or tools to add new questions.
 *
 * This dashboard is designed for high-level overviews and management tasks.
 */
import React from 'react'
import WelcomeSection from './dashboard/WelcomeSection'
import FilterSection from './dashboard/FilterSection'
import StatsCards from './dashboard/StatsCards'
import ChartsSection from './dashboard/ChartsSection'
import TopPerformers from './dashboard/TopPerformers'
import AddQuestionSection from './dashboard/AddQuestionSection'

const MainContent2 = () => {
  return (
    <div className="p-6 space-y-6 overflow-y-auto h-full">
      <div className="flex gap-6">
        <div className="w-1/2">
          <WelcomeSection />
        </div>
        <div className="w-1/2">
          <FilterSection />
        </div>
      </div>
      <StatsCards />
      <ChartsSection hideRevenue={true} />
      <TopPerformers />
      <AddQuestionSection />
    </div>
  )
}

export default MainContent2