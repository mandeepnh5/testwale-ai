import { FiCheckCircle } from "react-icons/fi";
/**
 * CircularProgress
 * A circular progress indicator for showing percentage-based values.
 * Props:
 * - value: main numeric or string value shown in center
 * - label: label below the circle
 * - subLabel: smaller label inside the circle below value (optional)
 * - percentage: percentage to fill (defaults to 75)
 */

export const CircularProgress = ({ value, label, subLabel, percentage = 75 }) => {
    const radius = 60;
    const strokeWidth = 12;
    const circumference = 2 * Math.PI * radius;
    // Ensure percentage is a valid number between 0 and 100
    const validPercentage = Math.min(Math.max(Number(percentage) || 0, 0), 100);
    const strokeDashoffset = circumference - (validPercentage / 100) * circumference;
  
    return (
      <div className="flex flex-col items-center justify-center p-4">
        <div className="relative w-[160px] h-[160px]">
          <svg className="transform -rotate-90 w-full h-full">
            <circle
              cx="80"
              cy="80"
              r={radius}
              stroke="#F3E8FF"
              strokeWidth={strokeWidth}
              fill="none"
            />
            <circle
              cx="80"
              cy="80"
              r={radius}
              stroke="#5E2F7C"
              strokeWidth={strokeWidth}
              fill="none"
              strokeDasharray={circumference}
              strokeDashoffset={String(strokeDashoffset)}
              strokeLinecap="round"
            />
          </svg>
          <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 w-20 flex flex-col items-center justify-center text-center">
            <span className="text-2xl text-gray-700 font-bold block">{value}</span>
            {subLabel && <span className="text-sm text-gray-800 block">{subLabel}</span>}
          </div>
        </div>
        <span className="mt-2 text-gray-600 font-medium">{label}</span>
      </div>
    );
  };
  
  /**
 * PerformanceCard
 * Displays a rating with a progress bar and icon based on three metrics.
 * Props:
 * - overallAccuracy: number
 * - attemptedQuestionsRatio: number
 * - timeRatio: number
 */
  export const PerformanceCard = ({ overallAccuracy, attemptedRatio, timeRatio}) => {
    // Calculate average of all metrics
    
    // Determine rating based on average
    let accuracyScore = overallAccuracy; // already out of 100
    let attemptScore = attemptedRatio;   // already out of 100
    let timeScore;

    // For timeRatio:
    // Ideal timeRatio is around 100%. If it's too low (rushing) or too high (too slow), penalize.
    if (timeRatio >= 80 && timeRatio <= 120) {
      timeScore = 100;
    } else if (timeRatio < 80) {
      timeScore = (timeRatio / 80) * 100; // linearly scaled down
    } else {
      timeScore = ((200 - timeRatio) / 80) * 100; // scaled penalty after 120%
      if (timeScore < 0) timeScore = 0;
    }

    // Assign weights
    const weightAccuracy = 0.5;
    const weightAttempt = 0.3;
    const weightTime = 0.2;

    const performanceScore =
      (accuracyScore * weightAccuracy) +
      (attemptScore * weightAttempt) +
      (timeScore * weightTime);

    // Categorize
    let rating;
    if (performanceScore >= 75) {
      rating = 'Advanced';
    } else if (performanceScore >= 50) {
      rating = 'Intermediate';
    } else {
      rating = 'Beginner';
    }

    return (
      <div className="bg-white rounded-lg shadow-sm p-8">
        <h2 className="text-xl font-semibold text-gray-800 mb-6">Performance Rating</h2>
        <div className="flex items-center justify-between">
          <div className="flex-1">
            <div className="mb-4">
              <span className="text-[32px] font-bold text-[#1F2937]">{rating}</span>
            </div>
            <div className="relative w-full h-2 bg-[#F3E8FF] rounded-full overflow-hidden">
              <div 
                className="absolute left-0 top-0 h-full bg-[#5E2F7C] rounded-full"
                style={{ width: `${overallAccuracy}%` }}
              />
            </div>
            <div className="mt-2 text-right text-sm text-gray-500">
              {overallAccuracy.toFixed(1)}% completed
            </div>
          </div>
          <div className="ml-8">
            <div className="w-24 h-24 rounded-full bg-[#F3E8FF] flex items-center justify-center">
              <FiCheckCircle className="w-12 h-12 text-[#5E2F7C]" />
            </div>
          </div>
        </div>
      </div>
    );
  };
  
  /**
 * BarChart
 * Renders a simple vertical bar chart for topic accuracy.
 * Props:
 * - data: [{ topic: string, accuracy: number }]
 */
export const BarChart = ({ data }) => {
  const maxValue = 100;
  const chartHeight = 256;

  return (
    <div className="w-full overflow-x-auto">
      <div
        className="flex items-end space-x-4 mb-4 min-w-max px-4 relative"
        style={{ height: `${chartHeight + 100}px`, overflow: 'visible' }}
      >
        {data.map((item, index) => {
          const barHeight = Math.max((item.accuracy / maxValue) * chartHeight, 10);
          return (
            <div
              key={index}
              className="w-24 flex flex-col items-center relative group"
              style={{ overflow: 'visible' }}
            >
              {/* Tooltip shown on hover */}
              <div
                className="absolute bottom-full mb-2 text-xs text-white bg-black px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity duration-300 z-20 whitespace-normal text-center max-w-[8rem]"
              >
                {item.topic}
              </div>

              {/* Bar */}
              <div
                className="w-full bg-[#5E2F7C] rounded-t-md transition-all duration-500"
                style={{ height: `${barHeight}px` }}
              />
            </div>
          );
        })}
      </div>
    </div>
  );
};





  
  /**
 * TopicProgressBar
 * Shows a horizontal progress bar for individual topic progress.
 * Props:
 * - topic: string
 * - completed: number (percent)
 */
  export const TopicProgressBar = ({ topic, completed }) => (
    <div className="mb-6">
      <div className="flex justify-between text-sm text-gray-600 mb-1">
        <span>{topic}</span>
        <span>{completed}% completed</span>
      </div>
      <div className="h-2 w-full bg-[#F3E8FF] rounded-full">
        <div 
          className="h-full bg-[#5E2F7C] rounded-full" 
          style={{ width: `${completed}%` }}
        ></div>
      </div>
    </div>
  );
  export const OverallStats = ({ attempted, correct, unattempted, incorrect, acquiredMarks, totalMarks }) => {
    const attemptedTotal = (Number(attempted) || 0) + (Number(unattempted) || 0);
    const attemptedPercent = attemptedTotal > 0 ? (Number(attempted) / attemptedTotal) * 100 : 0;
    const unattemptedPercent = attemptedTotal > 0 ? (Number(unattempted) / attemptedTotal) * 100 : 0;
  
    const correctTotal = (Number(correct) || 0) + (Number(incorrect) || 0);
    const correctPercent = correctTotal > 0 ? (Number(correct) / correctTotal) * 100 : 0;
    const incorrectPercent = correctTotal > 0 ? (Number(incorrect) / correctTotal) * 100 : 0;
  
    return (
      <div className="flex bg-white rounded-lg shadow-sm p-8 mt-4 gap-6">
        <div className="flex flex-col gap-4 flex-grow w-full md:w-3/4">
          {/* Attempted vs Unattempted */}
          <div>
            <div className="flex h-6 w-full rounded-full overflow-hidden">
              <div className="bg-purple-200 flex items-center justify-center text-xs text-black font-medium px-2" style={{ width: `${attemptedPercent}%` }}>
                {attempted}
              </div>
              <div className="bg-gray-200 flex items-center justify-center text-xs text-black font-medium px-2" style={{ width: `${unattemptedPercent}%` }}>
                {unattempted}
              </div>
            </div>
            <div className="flex justify-between text-xs mt-1 text-gray-400 font-semibold px-1">
              <span>Attempted Questions</span>
              <span>Unattempted</span>
            </div>
          </div>
  
          {/* Incorrect vs Correct */}
          <div>
            <div className="flex h-6 w-full rounded-full overflow-hidden">
              <div className="bg-red-500 flex items-center justify-center text-xs text-white font-semibold px-2" style={{ width: `${incorrectPercent}%` }}>
                {incorrect}
              </div>
              <div className="bg-green-500 flex items-center justify-center text-xs text-white font-semibold px-2" style={{ width: `${correctPercent}%` }}>
                {correct}
              </div>
            </div>
            <div className="flex justify-between text-xs mt-1 text-gray-400 font-semibold px-1">
              <span>Incorrect</span>
              <span>Correct</span>
            </div>
          </div>
        </div>
  
        {/* Acquired Marks Pill */}
        <div className="flex flex-col items-center justify-center w-full md:w-auto">
          <div className="flex items-center justify-center w-20 h-20 rounded-full border-4 border-purple-700">
            <div className="text-center text-purple-700 font-bold">
              <p className="text-[10px] font-medium">Acquired Marks</p>
              <p className="text-md">{acquiredMarks}/{totalMarks}</p>
            </div>
          </div>
        </div>
      </div>
    );
  };
  