/**
 * TestTaking.jsx
 *
 * This component renders the interactive test-taking interface, allowing users to
 * answer questions of various types (MCQ, descriptive, numerical, etc.), navigate
 * between questions, and submit the completed test for evaluation.
 *
 * Props:
 * - setSubmitted (function): Sets the submitted state in the parent component.
 * - selectedAnswers (array): Tracks the user's selected answers by question index.
 * - setSelectedAnswers (function): Setter for selectedAnswers array.
 * - selectedAnswersbyid (array/object): Tracks the user's answers by question ID.
 * - setSelectedAnswersbyid (function): Setter for selectedAnswersbyid.
 * - testData (array): Array of question objects to be rendered in the test.
 * - processTestResults (function): Callback to process and submit answers when test is completed.
 *
 * Behavior:
 * - Renders the current question and appropriate answer input component based on the question type.
 * - Displays progress bar and navigation (Previous/Next/Submit) buttons.
 * - Handles answer selection and updates local state accordingly.
 * - Resets to the first question when all answers are cleared (e.g., on test retry).
 */
import React, { useState, useEffect } from "react";
import { ChevronLeftNormal } from "../icons/ChevronLeftNormal";
import Navbar2 from "../components/Navbar2";
import IntegerType from "./AnswerTypes/IntegerType";
import DescriptType from "./AnswerTypes/DescriptType";
import MCQs from "./AnswerTypes/MCQs";
import MSelectQs from "./AnswerTypes/MSelectQs";
import NumericalType from "./AnswerTypes/NumericalType";
import QuestionRenderer from "../components/QuestionRenderer";

export default function TestTaking({
  setStatus,
  selectedAnswers,
  setSelectedAnswers,
  selectedAnswersbyid,
  setSelectedAnswersbyid,
  testData,
  processTestResults,
  checkAndLoadMore,
  totalTime,
}) {
  // Timer logic
  const [timeLeft, setTimeLeft] = useState(totalTime ? totalTime * 60 : 0); // seconds
  // Calculate the max timer string for box sizing (e.g., 99:59 for up to 99 min)
  const maxTimerString = totalTime ? `${String(Math.floor(totalTime)).padStart(2, '0')}:00` : '00:00';

  useEffect(() => {
    if (!totalTime) return;
    setTimeLeft(totalTime * 60);
  }, [totalTime]);

  useEffect(() => {
    if (!timeLeft || timeLeft <= 0) {
      if (timeLeft === 0) {
        // Auto-submit when timer runs out
        processTestResults();
        setStatus("result");
      }
      return;
    }
    const timer = setInterval(() => {
      setTimeLeft((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, [timeLeft, processTestResults, setStatus]);

  // Format timer as mm:ss
  const formatTime = (seconds) => {
    const m = Math.floor(seconds / 60).toString().padStart(2, '0');
    const s = (seconds % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [isLoadingMore, setIsLoadingMore] = useState(false);

  // Only check if testData is valid, don't show loading state
  console.log("testData===",testData);

  // Check if we're still loading more questions
  const isStillLoading = () => {
    const paginationInfo = window.testPaginationInfo;
    if (!paginationInfo) return false;
    
    const expectedTotal = paginationInfo.targetQuestions;
    const currentlyLoaded = testData.length;
    const hasMore = paginationInfo.hasNext;
    
    console.log(`🔍 Loading check: ${currentlyLoaded}/${expectedTotal} loaded, hasMore: ${hasMore}`);
    return currentlyLoaded < expectedTotal && hasMore;
  };

  // Check if current question is near the end and trigger loading check
  useEffect(() => {
    if (checkAndLoadMore) {
      checkAndLoadMore(currentQuestionIndex);
    }
    
    // Update loading state if we're approaching the end
    const stillLoading = isStillLoading();
    setIsLoadingMore(stillLoading);
    
    console.log(`📊 Question ${currentQuestionIndex + 1}/${testData.length}, Still loading: ${stillLoading}`);
  }, [currentQuestionIndex, testData.length, checkAndLoadMore]);

  if (!testData || !Array.isArray(testData) || testData.length === 0) {
    return null;
  }

  const currentQuestion = testData[currentQuestionIndex];

  // Guard: Do not render if current question is undefined

  if (!currentQuestion) {
    return null;
  }

  // Reset to first question if all answers are cleared (e.g., on retry)

  useEffect(() => {
    // Only reset if all answers are null (indicating a test retry)
    if (selectedAnswers.every((answer) => answer === null)) {
      setCurrentQuestionIndex(0);
    }
  }, [selectedAnswers]);
  

  const handleOptionSelect = (optionIndex, id) => {
    const newSelectedAnswers = [...selectedAnswers];
    newSelectedAnswers[currentQuestionIndex] = optionIndex;
    setSelectedAnswers(newSelectedAnswers);
    const newSelectedAnswersbyid = [...selectedAnswersbyid];
    newSelectedAnswersbyid[id] = optionIndex;
    setSelectedAnswersbyid(newSelectedAnswersbyid);
  };

  /**
   * Move to the next question (if available)
   */
  const handleNextQuestion = () => {
    if (currentQuestionIndex < testData.length - 1) {
      setCurrentQuestionIndex((prevIndex) => prevIndex + 1);
    }
  };

  /**
   * Check if we can move to next question or should show loading
   */
  const canMoveToNext = () => {
    return currentQuestionIndex < testData.length - 1;
  };

  /**
   * Check if this is truly the last question (all questions loaded)
   */
  const isTrulyLastQuestion = () => {
    const paginationInfo = window.testPaginationInfo;
    if (!paginationInfo) return currentQuestionIndex === testData.length - 1;
    
    const allQuestionsLoaded = testData.length >= paginationInfo.targetQuestions;
    const isLastInCurrentBatch = currentQuestionIndex === testData.length - 1;
    
    console.log(`🎯 Last question check: allLoaded=${allQuestionsLoaded}, lastInBatch=${isLastInCurrentBatch}`);
    return allQuestionsLoaded && isLastInCurrentBatch;
  };

  /**
   * Move to the previous question (if available)
   */

  const handlePreviousQuestion = () => {
    if (currentQuestionIndex > 0) {
      setCurrentQuestionIndex((prevIndex) => prevIndex - 1);
    }
  };
  /**
   * Submit the test: call parent result processor and mark as submitted
   */

  const handleSubmitTest = () => {
    processTestResults();
    setStatus("result");
  };

  // Calculate progress percentage based on total expected questions
  const getTotalExpectedQuestions = () => {
    const paginationInfo = window.testPaginationInfo;
    return paginationInfo?.targetQuestions || testData.length;
  };

  const progressPercentage = ((currentQuestionIndex + 1) / getTotalExpectedQuestions()) * 100;

  // Dynamic answer type rendering
  const input = {
    currentQuestion,
    currentQuestionIndex,
    selectedAnswers,
    setSelectedAnswers,
    selectedAnswersbyid,
    setSelectedAnswersbyid,
  };


  console.log("📌 Rendering question:", currentQuestion);
  console.log("📌 Question type:", currentQuestion.type);
  console.log("📌 Has image:", currentQuestion.image_present);
  console.log("📌 Image data length:", currentQuestion.image ? currentQuestion.image.length : 0);
  /**
   * Render the appropriate answer input type based on question.type
   * Customize this switch to support other types as needed.
   */

  const renderAnswerType = () => {
    switch (currentQuestion.type) {
      case "mcq":
        return <MCQs Input={input} />;
      case "long answer":
        return <DescriptType Input={input} />;
      case "short answer":
        return <DescriptType Input={input} />;
      case "single word":
        return <DescriptType Input={input} />;
      case "fill in the blanks":
        return <DescriptType Input={input} />;
      case "multiple correct":
        return <MSelectQs Input={input} />;
      case "integer type":
        return <IntegerType Input={input} />;
      case "numerical type":
        return <NumericalType Input={input} />;
      default:
        return null;
    }
  };

  return (
    <div className="flex flex-col items-center min-h-screen bg-[#f6effe]">
      {/* Top bar */}
      <div className="w-full mt-[-20px] h-[40px] mb-[100px] bg-white shadow-sm">
        <Navbar2 />
      </div>

      {/* Question Section */}
      <div className="flex-grow w-full bg-[#f0ddff91] border-t border-solid border-[#d9d9d9] py-8">
        <div className="max-w-[1440px] mx-auto px-4">
          <div className="w-full mb-8">
            <div className="flex justify-between items-center mb-2">
              <p className="font-medium text-[#2f2f68] text-xl">
                Question {currentQuestionIndex + 1} out of {getTotalExpectedQuestions()}
              </p>
              <div className="flex items-center gap-4">
                <p className="font-normal text-[#2f2f68] text-xl">
                  {progressPercentage.toFixed(0)}% completed
                </p>
                {/* Timer */}
                <div
                  className="flex items-center justify-center text-white px-6 py-2 rounded-xl shadow-lg text-xl font-bold border-2 border-[#e0cfff] transition-all duration-300"
                  style={{
                    minWidth: `calc(1.4em * ${maxTimerString.length} + 48px)`,
                    boxShadow: '0 4px 16px 0 #e0cfff55',
                    background: (() => {
                      // Gradient: #F0DDFF (completed) to #5F307D (left)
                      const percent = totalTime && timeLeft >= 0 ? timeLeft / (totalTime * 60) : 1;
                      const leftColor = '#5F307D';
                      const doneColor = '#D9D9D9';
                      // The gradient starts with doneColor (completed) and ends with leftColor (remaining)
                      // percent*100% is the stop for completed, rest is left
                      return `linear-gradient(90deg, ${doneColor} 0%, ${doneColor} ${(1 - percent) * 100}%, ${leftColor} ${(1 - percent) * 100}%, ${leftColor} 100%)`;
                    })()
                  }}
                >
                  <svg className="w-6 h-6 mr-3 drop-shadow" fill="none" stroke="currentColor" strokeWidth="2.5" viewBox="0 0 24 24">
                    <circle cx="12" cy="12" r="10" stroke="#f7ecff" strokeWidth="2.5" fill="none"/>
                    <path d="M12 7v5l3 2" stroke="#f7ecff" strokeWidth="2.5" strokeLinecap="round"/>
                  </svg>
                  <span style={{ display: 'inline-block', minWidth: `${maxTimerString.length}ch`, textAlign: 'center', width: '100%', letterSpacing: '0.05em', textShadow: '0 1px 8px #2f2f6840' }}>{formatTime(timeLeft)}</span>
                </div>
              </div>
            </div>
            <div className="w-full bg-[#d9d9d9] rounded-[15px] h-3.5">
              <div
                className="bg-[#5e2f7c] rounded-[15px] h-3.5"
                style={{ width: `${progressPercentage}%` }}
              ></div>
            </div>
          </div>

          <div className="bg-white border border-solid border-[#d9d9d9] rounded-[20px] p-8">
            <div className="font-medium text-[#2f2f68] text-[32px] mb-4">
              <QuestionRenderer content={currentQuestion.question} />
            </div>
            
            {/* Image display section */}
            {currentQuestion.image_present && currentQuestion.image && (
              <div className="mb-6 flex justify-center">
                <div className="relative">
                  <img 
                    src={`data:image/jpeg;base64,${currentQuestion.image}`}
                    alt="Question illustration"
                    className="max-w-full max-h-96 rounded-lg shadow-lg border border-gray-200"
                    style={{ 
                      objectFit: 'contain',
                      maxWidth: '100%',
                      height: 'auto'
                    }}
                    onError={(e) => {
                      console.error('Image failed to load for question:', currentQuestion.question_id);
                      e.target.style.display = 'none';
                    }}
                    onLoad={() => {
                      console.log('✅ Image loaded successfully for question:', currentQuestion.question_id);
                    }}
                  />
                  
                </div>
              </div>
            )}
            
            <div className="w-fit bg-[#f7ecff] px-3 py-1 rounded-md flex items-center justify-center mb-6 text-[#3e4954] text-xl">
              {currentQuestion.topic}
            </div>
            {renderAnswerType()}
            
            {/* Show loading indicator if we're at the end but more questions are coming */}
            {!canMoveToNext() && !isTrulyLastQuestion() && (
              <div className="mt-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
                <div className="flex items-center">
                  <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  <span className="text-blue-800 text-sm">Loading next questions in background...</span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Navigation */}
      <div className="w-full max-w-[1440px] mx-auto px-4 mt-8 mb-8 flex justify-between items-center">
        <button
          className={`flex items-center font-normal text-[#2f2f68] text-xl cursor-pointer ${
            currentQuestionIndex === 0 ? "opacity-50 cursor-not-allowed" : ""
          }`}
          onClick={handlePreviousQuestion}
          disabled={currentQuestionIndex === 0}
        >
          <ChevronLeftNormal className="w-5 h-5 mr-1" />
          Previous
        </button>
        
        {/* Dynamic right button based on loading state */}
        {canMoveToNext() ? (
          <button
            className="bg-[#5e2f7c] text-white font-semibold text-xl py-2 px-6 rounded-md cursor-pointer"
            onClick={handleNextQuestion}
          >
            Next
          </button>
        ) : isTrulyLastQuestion() ? (
          <button
            className="bg-[#001e32] text-white font-semibold text-xl py-2 px-6 rounded-md cursor-pointer"
            onClick={handleSubmitTest}
          >
            Submit Test
          </button>
        ) : (
          <button
            className="bg-gray-400 text-white font-semibold text-xl py-2 px-6 rounded-md cursor-not-allowed flex items-center"
            disabled
          >
            <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            Loading...
          </button>
        )}
      </div>
    </div>
  );
}
