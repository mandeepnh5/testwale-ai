import React, { useEffect, useState } from 'react'
import axios from 'axios'

const StudentParticipationChart = ({ period = 'daily' }) => {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchParticipationData = async () => {
      setLoading(true)
      try {
        const res = await axios.post(`/api/proxy/api/charts/participation`, {
          period: period
        })
        setData(res.data.data)
      } catch (error) {
        console.error("Error fetching participation data:", error)
        setData([])
      }
      setLoading(false)
    }

    fetchParticipationData()
  }, [period])

  const getLast7Months = () => {
    const now = new Date()
    const months = []
    for (let i = 6; i >= 0; i--) {
      const date = new Date(now.getFullYear(), now.getMonth() - i, 1)
      const monthLabel = date.toLocaleString('default', { month: 'short' }) // e.g., "Jun"
      months.push(monthLabel)
    }
    return months
  }

  const getLast7Days = () => {
    const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
    const today = new Date().getDay() // 0 (Sun) to 6 (Sat)
    const result = []

    for (let i = 6; i >= 0; i--) {
      const dayIndex = (today - i + 7) % 7
      result.push(days[dayIndex])
    }

    return result
  }

  const getLast7Weeks = () => {
    const now = new Date()
    const weeks = []

    for (let i = 6; i >= 0; i--) {
      const startOfWeek = new Date(now)
      startOfWeek.setDate(now.getDate() - now.getDay() - (i * 7)) // Previous Sunday
      const endOfWeek = new Date(startOfWeek)
      endOfWeek.setDate(startOfWeek.getDate() + 6) // Following Saturday

      const format = (date) =>
        `${String(date.getDate()).padStart(2, '0')} ${date.toLocaleString('default', { month: 'short' })}`

      weeks.push(`${format(startOfWeek)}–${format(endOfWeek)}`)
    }

    return weeks
  }


  const labels = {
    daily: getLast7Days(),
    weekly: getLast7Weeks(),
    monthly: getLast7Months()
  }

  const currentLabels = labels[period] || labels.daily
  const maxValue = Math.max(...data, 1)
  const yAxisValues = Array.from({ length: 6 }, (_, i) => Math.round((maxValue / 5) * i))

  console.log("Data:", data);

  return (
    <div className="h-80 relative bg-gray-50 p-4 rounded-lg">
      {loading ? (
        <p className="text-center text-gray-500">Loading...</p>
      ) : (
        <>
          {/* Y-axis labels + horizontal lines (your original implementation) */}
          <div className="absolute left-0 top-0 h-64 w-full flex flex-col justify-between z-0">
            {yAxisValues.reverse().map((value, index) => (
              <div key={index} className="w-full flex items-center">
                <span className="text-xs text-gray-500 w-12 text-right pr-2">{value}</span>
                <div className="flex-1 border-t border-gray-200"></div>
              </div>
            ))}
          </div>

          {/* Bar container with labels */}
          <div className="absolute left-16 top-0 right-4 h-68 flex items-end justify-between z-10">
            {data.map((value, index) => (
              <div key={index} className="flex flex-col items-center w-full">
                <div className="relative w-full h-60 flex items-end justify-center group">
                  <div 
                    className="w-12 bg-purple-600 rounded-t-lg transition-all duration-300 hover:bg-purple-700 hover:shadow-lg"
                    style={{ 
                      height: `${(value / maxValue) * 100}%`,
                      minHeight: '4px'
                    }}
                  >
                    <div className="absolute -top-8 left-1/2 transform -translate-x-1/2 bg-gray-800 text-white px-2 py-1 rounded text-xs opacity-0 group-hover:opacity-100 whitespace-nowrap">
                      {value} tests
                    </div>
                  </div>
                </div>
                <span className="text-xs font-medium text-gray-600 mt-2">{currentLabels[index]}</span>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  )

}

export default StudentParticipationChart
