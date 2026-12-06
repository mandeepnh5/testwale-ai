/**
 * TestPreview.jsx
 *
 * This component coordinates the test-taking and result-review experience.
 * It loads test data from URL parameters, renders the test-taking interface,
 * collects answers, and, upon submission, displays the results summary.
 *
 * State:
 * - Loads test data from the 'testData' URL parameter (JSON stringified array of question objects).
 * - Tracks answer selections, submission state, and times.
 * - Upon submission, posts results to the backend and displays TestResult.
 *
 * Flow:
 * - If not submitted, renders <TestTaking> for the user to answer questions.
 * - On submit, processes and posts answers, then renders <TestResult>.
 * - Handles loading/error states for data fetching.
 */
"use client";
import React, { useState, useEffect } from "react";
import TestTaking from "./TestTaking";
import TestResult from "./TestResult";
import { useSearchParams } from "next/navigation";
import GenerateTest from "./GenerateTest";
// import axios from 'axios'; // axios is no longer used for initial fetch
// import { useRouter } from 'next/navigation'; // useRouter is no longer needed for query params// Import useSearchParams
import { getAuth } from "firebase/auth";

export default function TestPreview() {
  // const router = useRouter(); // useRouter is no longer needed for query params // Initialize useSearchParams
  // Initialize testData as null initially
  // Optional: Fallback to sample data on error

  const [requestData, setRequestData] = useState(null);
  const [testData, setTestData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [loadingProgress, setLoadingProgress] = useState(null); // Add progress state
  const [status, setStatus] = useState("generate");
  const [category, setCategory] = useState(null);
  const [testResults, setTestResults] = useState(null);
  const [startTime, setStartTime] = useState(null);
  const [totalTime, setTotalTime] = useState(null);
  const [endTime, setEndTime] = useState(null);
  const searchParams = useSearchParams();
  useEffect(() => {
    setLoading(true);
    const CategoryFromUrl = searchParams.get("category");
    console.log("Category from URL:", CategoryFromUrl);
    if (CategoryFromUrl) setCategory(CategoryFromUrl);
    setLoading(false); // Set loading state while fetching topics
    // useSearchParams is a static hook, no dependencies needed for initial read
  }, []);

  const handleSubmit = async (data) => {
    setError(null); // Clear previous errors
    setLoading(true);
    setLoadingProgress(null); // Reset progress
    console.log("data", data);
    setRequestData(data);
    setStartTime(Date.now()); // Store as milliseconds timestamp
    setTotalTime(data.time);

    try {
      const auth = getAuth();
      const user = auth.currentUser;
      if (!user) throw new Error("User not logged in");

      const token = await user.getIdToken();
      console.log("Generating test with data:", data);

      let allQuestions = [];
      let targetQuestions = data.numQuestions || 5;

      // Load first batch of 5 questions immediately
      console.log("Fetching initial 5 questions...");
      setLoadingProgress({
        current: 0,
        target: targetQuestions,
        page: 1
      });

      const res = await fetch("/api/proxy/api/generate-test", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          requestData: {
            ...data,
            page: 1
          },
          category,
          startTime: new Date().toISOString()
        }),
      });

      if (!res.ok) {
        const errorBody = await res.text();
        throw new Error(
          `HTTP error! status: ${res.status}, body: ${errorBody}`
        );
      }

      const responseData = await res.json();
      allQuestions = [...responseData.sampleData];

      console.log(`Loaded initial ${allQuestions.length} questions`);

      // Set initial questions and start the test
      setTestData(allQuestions);
      setLoadingProgress(null); // Clear initial loading
      setLoading(false); // Allow test to start

      // Store pagination info and target for background loading
      window.testPaginationInfo = {
        hasNext: responseData.pagination.hasNext,
        currentPage: 1,
        targetQuestions: targetQuestions,
        loadedQuestions: allQuestions.length,
        token: token,
        requestData: data,
        category: category
      };

      console.log("Test started with initial questions. Background loading will continue...");

      // Automatically start loading next batch after a short delay
      if (responseData.pagination.hasNext && responseData.pagination.remainingQuestions > 0) {
        setTimeout(() => {
          console.log("🚀 Auto-triggering background load for next batch...");
          loadMoreQuestions();
        }, 2000); // Load next batch after 2 seconds
      } else {
        console.log("✅ All questions loaded in initial batch");
      }

    } catch (err) {
      console.error("Error generating initial test questions:", err);
      setError(err.message || "An error occurred during test generation.");
      setLoadingProgress(null);
      setLoading(false);
    }
  };

  const [selectedAnswers, setSelectedAnswers] = useState([]);
  const [selectedAnswersbyid, setSelectedAnswersbyid] = useState([]);

  // Background loading function
  const loadMoreQuestions = async () => {
    console.log(`🔄 loadMoreQuestions called`);

    if (!window.testPaginationInfo || !window.testPaginationInfo.hasNext) {
      console.log(`❌ Cannot load more - paginationInfo: ${!!window.testPaginationInfo}, hasNext: ${window.testPaginationInfo?.hasNext}`);
      return; // No more questions to load
    }

    const info = window.testPaginationInfo;
    if (info.loadedQuestions >= info.targetQuestions) {
      console.log(`✅ Already loaded enough questions: ${info.loadedQuestions}/${info.targetQuestions}`);
      return; // Already loaded target number of questions
    }

    try {
      console.log(`📡 Background loading page ${info.currentPage + 1}...`);

      const res = await fetch("/api/proxy/api/generate-test", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${info.token}`,
        },
        body: JSON.stringify({
          requestData: {
            ...info.requestData,
            page: info.currentPage + 1
          },
          category: info.category,
          startTime: new Date().toISOString()
        }),
      });

      if (!res.ok) {
        console.error("❌ Background loading failed:", res.status);
        return;
      }

      const responseData = await res.json();
      console.log(`✅ Background load response:`, responseData);

      // Update testData with new questions
      setTestData(prevData => {
        const newQuestions = [...prevData, ...responseData.sampleData];
        console.log(`🔥 Background loaded ${responseData.sampleData.length} more questions. Total: ${newQuestions.length}`);
        return newQuestions;
      });

      // Update pagination info
      window.testPaginationInfo = {
        ...info,
        hasNext: responseData.pagination.hasNext,
        currentPage: info.currentPage + 1,
        loadedQuestions: info.loadedQuestions + responseData.sampleData.length
      };

      console.log(`📊 Updated pagination info:`, window.testPaginationInfo);

      // Continue loading more questions automatically if needed
      if (responseData.pagination.hasNext && responseData.pagination.remainingQuestions > 0) {
        setTimeout(() => {
          console.log("🔄 Auto-continuing background load...");
          loadMoreQuestions();
        }, 3000); // Wait 3 seconds before loading next batch
      } else {
        console.log("✅ All target questions have been loaded");
      }

    } catch (err) {
      console.error("❌ Error in background loading:", err);
    }
  };

  // Function to check if we need to load more questions (simplified - mostly for logging now)
  const checkAndLoadMore = (currentQuestionIndex) => {
    console.log(`🔍 User on question ${currentQuestionIndex + 1} of ${testData?.length || 0} loaded`);

    if (!testData || !window.testPaginationInfo) {
      return;
    }

    const questionsRemaining = testData.length - currentQuestionIndex;
    console.log(`📊 Questions remaining: ${questionsRemaining}, Target total: ${window.testPaginationInfo.targetQuestions}`);

    // Just log for monitoring - background loading happens automatically now
    if (questionsRemaining <= 2 && window.testPaginationInfo.hasNext) {
      console.log(`⚠️ Getting close to end - only ${questionsRemaining} questions left`);
    }
  };

  // Reset answers/start time when testData is (re)loaded or test is reset
  useEffect(() => {
    if (status === "taking" && testData) {
      // Update selectedAnswers array to match current testData length
      setSelectedAnswers(prevAnswers => {
        // If testData is longer than current answers, extend the array
        if (testData.length > prevAnswers.length) {
          const newAnswers = [...prevAnswers];
          // Fill the new positions with empty strings
          while (newAnswers.length < testData.length) {
            newAnswers.push('');
          }
          console.log(`📝 Extended selectedAnswers from ${prevAnswers.length} to ${newAnswers.length}`);
          return newAnswers;
        }
        // If first time or reset, initialize with correct length
        if (prevAnswers.length === 0) {
          console.log(`📝 Initialized selectedAnswers with length ${testData.length}`);
          return Array(testData.length).fill('');
        }
        return prevAnswers;
      });

      // Update selectedAnswersbyid array to match current testData length
      setSelectedAnswersbyid(prevAnswers => {
        // If testData is longer than current answers, extend the array
        if (testData.length > prevAnswers.length) {
          const newAnswers = [...prevAnswers];
          // Fill the new positions with empty strings
          while (newAnswers.length < testData.length) {
            newAnswers.push('');
          }
          console.log(`📝 Extended selectedAnswersbyid from ${prevAnswers.length} to ${newAnswers.length}`);
          return newAnswers;
        }
        // If first time or reset, initialize with correct length
        if (prevAnswers.length === 0) {
          console.log(`📝 Initialized selectedAnswersbyid with length ${testData.length}`);
          return Array(testData.length).fill('');
        }
        return prevAnswers;
      });

      // Only reset start time on first load, not when new questions are added
      if (!startTime) {
        setTestResults(null);
        setStartTime(Date.now());
      }
    } else if (status !== "taking") {
      setStartTime(null);
    }
  }, [status, testData]); // Add testData to dependency array

  //uncomment during API integration
  /**
   * Submits the test answers to the backend for result calculation.
   * Sets testResults with the response for <TestResult>.
   */
  console.log(testData, "testData in TestPreview");
  const processTestResults = async () => {
    setStatus("result");
    const endTime = Date.now();
    setEndTime(endTime);

    // Validate that we have complete test data
    console.log("🔍 Validating complete test data before submission:");
    console.log(`📊 Test Data: ${testData.length} questions loaded`);
    console.log(`📝 Selected Answers: ${selectedAnswers.length} answers`);

    const expectedTotalQuestions = window.testPaginationInfo?.targetQuestions || requestData?.numQuestions || testData.length;
    console.log(`🎯 Expected total questions: ${expectedTotalQuestions}`);
    console.log(`📋 Request data numQuestions: ${requestData?.numQuestions}`);
    console.log(`📊 Pagination target: ${window.testPaginationInfo?.targetQuestions}`);

    if (testData.length !== selectedAnswers.length) {
      console.error("❌ Data mismatch - questions and answers don't align");
      setError(new Error("Test data incomplete. Please refresh and try again."));
      return;
    }

    // Ensure we have all questions loaded (not just the last batch)
    if (testData.length < expectedTotalQuestions) {
      console.error(`❌ Missing questions: ${testData.length}/${expectedTotalQuestions} loaded`);
      setError(new Error("Not all questions loaded. Please wait and try again."));
      return;
    }

    console.log("✅ All validations passed - proceeding with submission");
    
    // Ensure we have a valid startTime
    const validStartTime = typeof startTime === 'number' ? startTime : Date.now();
    console.log("📅 Using startTime (milliseconds):", validStartTime);

    try {
      console.log("📤 Submitting complete test results (progressive loading system)...");
      const auth = getAuth();
      const user = auth.currentUser;
      if (!user) throw new Error("User not logged in");

      const token = await user.getIdToken();

      // console.log("hello from TestPreview processTestResults");
      // console.log("Submitting answers:", selectedAnswers);
      // console.log("Test data being submitted:", testData.map((q, i) => ({
      //   ...q,
      //   options: q.options || [],
      //   answer: selectedAnswers[i],
      // })));
      // console.log("Start time for submission (milliseconds):", startTime);
      // console.log("Category for submission:", category);

      const res = await fetch("/api/proxy/api/result", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          selectedAnswers,
          testData: testData.map((q, i) => ({
            ...q,
            options: q.options || [],
            answer: selectedAnswers[i],
          })),
          startTime: validStartTime,
          category
        }),
      });

      console.log("API Result Response object:", res);

      if (!res.ok) {
        console.error("API Error Response:", res);
        const errorText = await res.text(); // Read as text in case it's not JSON
        console.error("API Error Response Body:", errorText);
        throw new Error(`HTTP error! status: ${res.status}`);
      }

      const resultsData = await res.json();
      console.log("Test submission successful, results data:", resultsData);

      // Check if the expected data structure is present
      if (resultsData?.testResults) {
        setTestResults(resultsData.testResults); // Set the state with the nested results
      } else {
        console.error("API response did not contain testResults", resultsData);
        // Handle this case, maybe set an error state or display a message
        setError(new Error("Invalid results data from API"));
      }
    } catch (err) {
      console.error("Error processing test results:", err);
      // Optionally, set an error state for the user
      // setError(err);
    }
  };

  // Show loading or error state while fetching data
  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-screen bg-[#f6effe]">
        <div className="text-xl text-[#2f2f68] mb-4">
          {loadingProgress ? "Loading initial questions..." : "Loading test data..."}
        </div>
        {loadingProgress && (
          <div className="text-center">
            <div className="text-lg text-[#2f2f68] mb-2">
              Preparing first {Math.min(5, loadingProgress.target)} questions...
            </div>
            <div className="w-64 bg-gray-200 rounded-full h-2">
              <div
                className="bg-[#8b5fbf] h-2 rounded-full transition-all duration-300 animate-pulse"
                style={{
                  width: "60%" // Show progress for initial load
                }}
              ></div>
            </div>
            <div className="text-sm text-gray-600 mt-2">
              Remaining questions will load in background
            </div>
          </div>
        )}
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-[#f6effe]">
        <div className="text-xl text-[#2f2f68]">
          Error loading test data. Please try again.
        </div>
      </div>
    );
  }


  // Render test components once data is loaded
  return (
    <>
      {status === "generate" ? (
        <GenerateTest
          handleSubmit={handleSubmit}
          setStatus={setStatus}
        />
      ) : status === "taking" ? (
        <TestTaking
          setStatus={setStatus}
          selectedAnswers={selectedAnswers}
          setSelectedAnswers={setSelectedAnswers}
          selectedAnswersbyid={selectedAnswersbyid}
          setSelectedAnswersbyid={setSelectedAnswersbyid}
          testData={testData}
          processTestResults={processTestResults}
          checkAndLoadMore={checkAndLoadMore}
          totalTime={totalTime}
        />
      ) : (
        <TestResult
          results={testResults}
          setStatus={setStatus}
          totalTime={totalTime}
          startTime={startTime}
          endTime={endTime}
        />
      )}
    </>
  );
}
