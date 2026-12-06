/**
 * MainContent.jsx
 *
 * This component serves as the main dashboard content for authenticated users.
 * It displays personalized information, stats, recent activities, progress charts,
 * topics to focus on, and useful resources. The dashboard is interactive and responsive,
 * providing a summary of the user's test-taking history and areas for improvement.
 *
 * Props:
 * - name: User's display name.
 * - totalTestsTaken: Number of tests the user has taken.
 * - AverageAccuracy: User's average accuracy percentage.
 * - WeakTopics: Number or list of weak topics for the user.
 * - Progress: Object mapping topic names to accuracy percentages.
 * - recentActivities: Array of recent activity objects (title, score, date).
 * - topicsToFocus: Array of objects { title, progress, accuracy } for weak topics.
 * - resources: Array of objects { id, description } for resources.
 * - handleGenerateTest: Function to call when the "Generate Test" button is pressed.
 * - selectedCategory: Selected grade or exam category; required to generate a test.
 *
 * Features:
 * - Shows an alert modal if user tries to generate a test without selecting a category.
 * - Displays greeting, stats, and test generator button.
 * - Lists recent activities and progress per topic.
 * - Highlights topics to focus on and provides resource links.
 * - Fully responsive layout for all screen sizes.
 */
import Link from "next/link";
import React, {useState} from "react";
import { useRouter } from "next/navigation";

const MainContent = ({
  name,
  totalTestsTaken,
  AverageAccuracy,
  WeakTopics,
  Progress,
  recentActivities,
  topicsToFocus,
  resources,
  handleGenerateTest,
  selectedCategory
}) => {
  const [showAlert, setShowAlert] = useState(false);

  const checkCategoryBeforeGenerate = () => {
    if (!selectedCategory) {
      setShowAlert(true);
    } else {
      handleGenerateTest();
    }
  };

  return (
    <section className="mt-4 flex-grow p-2 md:p-4 overflow-y-auto">
      {/* Alert Modal */}
      {showAlert && (
        <div className="fixed inset-0 bg-black bg-opacity-40 flex justify-center items-center z-50">
          <div className="bg-white p-6 rounded-lg shadow-md max-w-sm w-full text-center">
            <h2 className="text-xl font-semibold text-[#2f2f68] mb-4">Missing Information</h2>
            <p className="text-gray-700 mb-4">
              Please select a grade or exam category before generating the test.
            </p>
            <button
              onClick={() => setShowAlert(false)}
              className="px-4 py-2 bg-[#5e2f7c] text-white rounded"
            >
              OK
            </button>
          </div>
        </div>
      )}

      {/* Top Greeting Section */}
      <div className="bg-[#f7ecff] rounded-[10px] px-3 py-4 md:px-4 md:py-6 mb-3 md:mb-4 flex justify-between items-center">
        <div>
          <h1 className="text-lg md:text-2xl font-bold text-[#2f2f68] mb-1 md:mb-2">Hi, {name}</h1>
          <p className="text-xs md:text-base text-[#2f2f68]">
            Generate personalized tests and improve your weak points
          </p>
        </div>
        <div className="hidden md:block w-24 aspect-square bg-[#D9D9D9] rounded-full"></div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2 md:gap-4 mb-3 md:mb-4">
        {[{ title: "Total Tests Taken", value: totalTestsTaken || 0 },
          { title: "Average Accuracy", value: AverageAccuracy || "0%" },
          { title: "Weak Topics", value: WeakTopics || 0 },
        ].map((item, index) => (
          <div key={index} className="bg-[#5e2f7c] text-white p-3 md:p-4 rounded-[10px] flex flex-col items-center justify-center space-y-1 md:space-y-2 text-center">
            <h3 className="text-xs sm:text-sm md:text-base font-semibold">{item.title}</h3>
            <p className="text-2xl sm:text-3xl md:text-4xl font-bold">{item.value}</p>
          </div>
        ))}
      </div>

      {/* Generate Test Button */}
      <div className="flex justify-between bg-[#f7ecff] rounded-[10px] p-3 md:p-4 mb-3 md:mb-4">
        <h2 className="text-lg md:text-2xl font-bold text-[#2f2f68] mb-1 md:mb-2">AI Test Generator</h2>
        <button
          type="button"
          onClick={checkCategoryBeforeGenerate}
          className="bg-[#001e32] text-white text-base md:text-xl px-3 md:px-4 py-1.5 md:py-2 rounded-[10px]"
        >
          Generate Test
        </button>
      </div>
    <div className="grid grid-cols-1 gap-2 md:gap-4 mb-3 md:mb-4">

  
  
  <div className="bg-[#001E32] rounded-[10px] px-4 py-6 text-white text-center">
  <h2 className="text-lg md:text-4xl font-bold mb-4">Got Doubts</h2>

  <div className="flex flex-col md:flex-row justify-center items-center gap-6">
    {/* Left Side - Image */}
    <img src="/images/doubtask.png" alt="Doubt assistance" className="w-[180px]" />

    {/* Right Side - Upload Box */}
    <Link href="/doubtup">
  <div className="rounded-lg p-4 border flex flex-col border-white items-center justify-center w-[150px] h-[150px] cursor-pointer transition hover:scale-105">
    <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center justify-center">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        className="h-8 w-8 text-white mb-2"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        strokeWidth={2}
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M4 16v1a2 2 0 002 2h12a2 2 0 002-2v-1M12 12V4m0 0l-4 4m4-4l4 4"
        />
      </svg>
      <p className="text-xs text-center">Upload your Doubt Here</p>
    </label>
  </div>
</Link>
  </div>
</div>


  {/* Summarize PPT */}
   <div className="bg-[#001E32] rounded-[10px] px-4 py-6 text-white text-center">
  <h2 className="text-lg md:text-4xl font-bold mb-4">Summarize your PPT</h2>

  <div className="flex flex-col md:flex-row justify-center items-center gap-6">
    {/* Left Side - Image */}
    <img src="/images/pptask.png" alt="PPT summarization" className="w-[180px]" />

   {/* Right Side - Upload Box */}
<Link href="/pptup">
  <div className="rounded-lg p-4 border flex flex-col border-white items-center justify-center w-[150px] h-[150px] cursor-pointer transition hover:scale-105">
    <label htmlFor="file-upload" className="cursor-pointer flex flex-col items-center justify-center">
      <svg
        xmlns="http://www.w3.org/2000/svg"
        className="h-8 w-8 text-white mb-2"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
        strokeWidth={2}
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          d="M4 16v1a2 2 0 002 2h12a2 2 0 002-2v-1M12 12V4m0 0l-4 4m4-4l4 4"
        />
      </svg>
      <p className="text-xs text-center">Upload your PPT Here</p>
    </label>
  </div>
</Link>

    
  </div>
</div>
</div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 md:gap-4 mb-3 md:mb-4">
        <div className="bg-[#f7ecff] rounded-[10px] p-3 md:p-4">
          <h2 className="text-lg md:text-2xl font-bold text-[#2f2f68] mb-1 md:mb-2 text-center">
            Recent Activities
          </h2>
          {recentActivities &&
            recentActivities.map((activity, index) => (
              <div key={index} className="bg-white p-2 md:p-3 rounded-lg mb-2">
                <h3 className="font-semibold text-[#2f2f68] text-sm">
                  {activity.title}
                </h3>
                <div className="flex justify-between items-center">
                  <span className="bg-[#05ff6f82] text-[#2f2f68] text-xs px-2 py-0.5 rounded">
                    Score - {activity.score}
                  </span>
                  <span className="text-[#2f2f68] text-xs">{activity.date}</span>
                </div>
              </div>
            ))}
        </div>

        <div className="bg-[#f7ecff] rounded-[10px] p-3 md:p-4">
          <h2 className="text-lg md:text-2xl font-bold text-[#2f2f68] mb-1 md:mb-2 text-center">
            Your Progress
          </h2>
          {Progress &&
            typeof Progress === 'object' &&
            Object.keys(Progress).map((topic, index) => (
              <div key={index} className="mb-2">
                <h3 className="font-semibold text-[#2f2f68] text-sm mb-1">
                  {topic}
                </h3>
                <div className="w-full bg-[#d9d9d9] rounded-full h-2">
                  <div
                    className="bg-[#5e2f7c] h-2 rounded-full"
                    style={{ width: `${Progress[topic]}%` }}
                  ></div>
                </div>
                <div className="text-right text-xs text-[#2f2f68]">
                  {Progress[topic]}% Accuracy
                </div>
              </div>
            ))}
        </div>
      </div>

      <div className="bg-[#f7ecff] rounded-[10px] p-3 md:p-4 mb-3 md:mb-4">
        <h2 className="text-lg md:text-2xl font-bold text-[#2f2f68] mb-1 md:mb-2 text-center">
          Topics to Focus on
        </h2>
        {topicsToFocus.map((topic, index) => (
          <div key={index} className="bg-white p-2 md:p-3 rounded-lg mb-2">
            <h3 className="font-semibold text-[#2f2f68] text-sm">
              {topic.title}
            </h3>
            <div className="w-full bg-[#d9d9d9] rounded-full h-2 mt-1">
              <div
                className="bg-[#5e2f7c] h-2 rounded-full"
                style={{ width: `${topic.progress}%` }}
              ></div>
            </div>
            <div className="text-right text-xs text-[#2f2f68]">
              {topic.accuracy} Accuracy
            </div>
          </div>
        ))}
      </div>

      <div className="bg-[#f7ecff] rounded-[10px] p-3 md:p-4">
        <h2 className="text-lg md:text-2xl font-bold text-[#2f2f68] mb-1 md:mb-2 text-center">
          Resources
        </h2>
        {resources.map((resource) => (
          <div
            key={resource.id}
            className="bg-white p-2 md:p-3 border border-solid text-gray-600 text-sm md:text-base border-[#2f2f68] mb-2"
          >
            {resource.description}
          </div>
        ))}
      </div>
    </section>
  );
};

export default MainContent;
