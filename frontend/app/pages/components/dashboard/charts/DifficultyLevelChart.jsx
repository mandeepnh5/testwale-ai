import React, { useEffect, useState } from 'react'
import axios from 'axios'

const DifficultyLevelChart = ({ period = 'daily' }) => {
  const [difficultyData, setDifficultyData] = useState({ easy: 0, medium: 0, hard: 0 })
  const [loading, setLoading] = useState(true)
  const chartColor = '#5E2F7C'

  useEffect(() => {
    const fetchDifficultyData = async () => {
      setLoading(true)
      try {
        const res = await axios.post(`/api/proxy/api/charts/difficulty`, {
          period: period
        })
        setDifficultyData(res.data)
      } catch (error) {
        console.error("Error fetching difficulty data:", error)
        setDifficultyData({ easy: 0, medium: 0, hard: 0 })
      }
      setLoading(false)
    }

    fetchDifficultyData()
  }, [period])

  const CircularProgress = ({ value, label }) => {
    const circumference = 2 * Math.PI * 40
    const strokeDashoffset = circumference - (value / 100) * circumference

    return (
      <div className="flex flex-col items-center">
        <div className="relative w-36 h-36">
          <svg className="w-full h-full transform -rotate-90" viewBox="0 0 100 100">
            <circle cx="50" cy="50" r="40" stroke="#e5e7eb" strokeWidth="8" fill="none" />
            <circle
              cx="50"
              cy="50"
              r="40"
              stroke={chartColor}
              strokeWidth="8"
              fill="none"
              strokeDasharray={circumference}
              strokeDashoffset={strokeDashoffset}
              strokeLinecap="round"
            />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center flex-col">
            <span className="text-2xl font-bold text-gray-800">{value}%</span>
            <span className="text-sm text-gray-600 mt-1">{label}</span>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      {loading ? (
        <p className="text-center text-gray-500">Loading...</p>
      ) : (
        <>
          <div className="flex justify-between items-center px-4 mb-4">
            <CircularProgress value={difficultyData.easy} label="Easy" />
            <CircularProgress value={difficultyData.medium} label="Medium" />
            <CircularProgress value={difficultyData.hard} label="Hard" />
          </div>

          <div className="flex justify-center items-center space-x-6">
            {['Easy', 'Medium', 'Hard'].map((level) => (
              <div key={level} className="flex items-center">
                <div 
                  className="w-3 h-3 rounded-full mr-2"
                  style={{ backgroundColor: chartColor }}
                ></div>
                <span className="text-xs text-gray-600">{level} Level</span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

export default DifficultyLevelChart