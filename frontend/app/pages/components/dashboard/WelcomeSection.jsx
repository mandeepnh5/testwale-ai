/**
 * @file WelcomeSection.jsx
 * @description
 *   Simple dashboard welcome section with a message and subtitle.
 *   Used at the top of the dashboard page for user greeting.
 */

import React from 'react'

const WelcomeSection = () => {
  return (
    <section className="bg-white rounded-lg p-6 shadow-sm h-[140px] flex items-center">
      <div className="text-center w-full">
        <h1 className="text-3xl font-semibold text-gray-800 mb-2">Welcome Back...</h1>
        <p className="text-gray-600">Lorem ipsum dolor sit amet, consectetur adipiscing elit</p>
      </div>
    </section>
  )
}

export default WelcomeSection
