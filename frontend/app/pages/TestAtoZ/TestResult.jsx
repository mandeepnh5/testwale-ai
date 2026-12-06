/**
 * TestResult.jsx
 *
 * Displays the results summary after the user submits a test.
 * Shows overall accuracy, attempted questions, time taken, topicwise accuracy, and
 * a list of topics for focused study. Provides options to retry the test or return
 * to the dashboard.
 *
 * Props:
 * - results: Object containing test analytics and statistics.
 *      - totalQuestions (number)
 *      - attemptedQuestions (number)
 *      - correctAnswers (number)
 *      - overallAccuracy (number or string, percent)
 *      - timeTaken (number or string, minutes or time string)
 *      - topicResults (object, topic-wise stats)
 * - setSubmitted: Function to set the test as not submitted (for retry).
 * - totalTime: The total test time allowed (minutes).
 * - startTime: Start time timestamp (optional, ms since epoch).
 * - endTime: End time timestamp (ms since epoch).
 */
"use client";
import React from "react";
import Navbar2 from "../components/Navbar2";
import {
  CircularProgress,
  PerformanceCard,
  BarChart,
  TopicProgressBar,
  OverallStats,
} from "./ResultUtils";
import Link from "next/link";

export default function TestResult({
  results,
  setStatus,
  totalTime,
  startTime,
  endTime,
}) {
  console.log("TestResult received startTime:", startTime);
  // Destructure result stats
  const {
    totalQuestions,
    attemptedQuestions,
    correctAnswers,
    overallAccuracy,
    timeTaken,
    topicResults,
    totalmarksObtianed,
    totalmarks
  } = results || {};
  console.log("TestResult received timeTaken:", totalTime);

  // Safely calculate metrics, defaulting to 0 if data is unavailable or invalid
  const overallAccuracyPercentage = parseFloat(overallAccuracy) || 0;
  const attemptedQuestionsPercentage =
    totalQuestions && attemptedQuestions !== undefined && totalQuestions > 0
      ? (attemptedQuestions / totalQuestions) * 100
      : 0;
  const timeRatioPercentage =
    timeTaken !== undefined && totalTime !== undefined && totalTime > 0
      ? (timeTaken / totalTime) * 100
      : 0;
  const markpercentage =
    totalmarks !== undefined && totalmarksObtianed !== undefined && totalmarks > 0
      ? (totalmarksObtianed / totalmarks) * 100
      : 0;

  // Calculate end time Format end time for display
  let endTimeDisplay = "--:-- --"; // Default display
  if (endTime) console.log(endTime, "endTime in TestResult");
  const endTimeDate = new Date(endTime);
  endTimeDisplay = endTimeDate.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  });

  // Prepare data for BarChart and TopicProgressBar
  const barChartData = topicResults
    ? Object.keys(topicResults).map((topic) => {
        const data = topicResults[topic];
        return {
          topic: topic,
          accuracy:
            data.totalQuestions > 0 && data.attemptedQuestions > 0
              ? (data.correctAnswers / data.totalQuestions) * 100
              : 0,
        };
      })
    : [];


  const topicProgressData = topicResults
    ? Object.keys(topicResults).map((topic) => ({
        topic: topic,
        completed:
          topicResults[topic].totalQuestions > 0
            ? parseFloat(
                (
                  (topicResults[topic].attemptedQuestions /
                    topicResults[topic].totalQuestions) *
                  100
                ).toFixed(2)
              )
            : 0,
      }))
    : [];


  return (
    <div className="flex flex-col items-center min-h-screen bg-[#f6effe]">
      <div className="w-full mt-[-20px] h-[40px] mb-[150px] bg-white shadow-sm">
        <Navbar2 />
      </div>
      <div className="mx-auto px-4 sm:px-6 lg:px-8">
        <div className="mb-8">
          <h1 className="text-[32px] font-bold text-[#1F2937]">Result</h1>
          <p className="text-gray-500">Test completed at {endTimeDisplay}</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white rounded-lg shadow-sm p-4">
            <CircularProgress
              value={
                overallAccuracy !== undefined ? `${overallAccuracy}%` : "--%"
              }
              label="Overall Accuracy"
              subLabel="Good Going"
              percentage={overallAccuracyPercentage}
            />
          </div>
          <div className="bg-white rounded-lg shadow-sm p-4">
            <CircularProgress
              value={
                totalQuestions !== undefined
                  ? `${attemptedQuestions}/${totalQuestions}`
                  : "--/--"
              }
              label="Questions Attempted"
              percentage={attemptedQuestionsPercentage}
            />
          </div>
          <div className="bg-white rounded-lg shadow-sm p-4">
            <CircularProgress
              value={timeTaken || "-- min"}
              label="Time taken"
              percentage={timeRatioPercentage}
            />
          </div>
        </div>

        <div className="mt-6">
          <PerformanceCard
            overallAccuracy={overallAccuracyPercentage}
            attemptedQuestionsRatio={attemptedQuestionsPercentage}
            timeRatio={timeRatioPercentage}
          />
        </div>
        <OverallStats
          attempted={Number(attemptedQuestions) || 0}
          correct={Number(correctAnswers) || 0}
          unattempted={Number(totalQuestions || 0) - Number(attemptedQuestions || 0)}
          incorrect={Number(totalQuestions || 0) - Number(correctAnswers || 0)}
          acquiredMarks={Number(totalmarksObtianed) || 0}
          totalMarks={Number(totalmarks) || 0}
        />

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mt-8">
          <div className="bg-white rounded-lg shadow-sm p-8">
            <h2 className="text-xl font-semibold text-gray-800 mb-6">
              Topicwise Accuracy
            </h2>
            <BarChart data={barChartData} />
            <div className="mt-8 space-y-4">
              {topicProgressData.map((topicData, index) => (
                <TopicProgressBar
                  key={index}
                  topic={topicData.topic}
                  completed={topicData.completed}
                />
              ))}
            </div>
          </div>

          <div className="bg-white rounded-lg shadow-sm p-8 flex flex-col min-h-[600px]">
            <div className="flex-1">
              <h2 className="text-xl font-semibold text-gray-800 mb-6">
                Topics to Focus on
              </h2>
              <div className="space-y-4">
                {topicResults &&
                  Object.keys(topicResults).map((topic, index) => (
                    <div key={index} className="text-gray-600">
                      {topic}
                    </div>
                  ))}
              </div>
            </div>

            <div className="space-y-4">
              <button
                  className="bg-[#5e2f7c] text-white font-semibold text-xl py-1 px-6 rounded-md mt-6"
                  onClick={() => setStatus("analyze")}
              >
                View Detailed Analysis
              </button>
              <button
                className="w-full bg-[#001529] text-white py-3 px-6 rounded-lg hover:bg-opacity-90 transition-colors"
                onClick={() => setStatus("taking")}
              >
                Retry Test
              </button>
              <Link
                href="/dashboard"
                className="w-full bg-[#5E2F7C] text-white py-3 px-6 rounded-lg hover:bg-opacity-90 transition-colors"
              >
                Back to Dashboard
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
