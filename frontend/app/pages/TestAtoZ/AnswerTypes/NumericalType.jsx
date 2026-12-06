"use client";
import React from "react";
/**
 * NumericalType
 * Input for any number (can be float, negative), no restriction.
 * Updates selectedAnswers/currentQuestionIndex and selectedAnswersbyid[currentQuestion.id].
 *
 * Props:
 * - Input: {
 *     currentQuestion,
 *     currentQuestionIndex,
 *     selectedAnswers,
 *     setSelectedAnswers,
 *     selectedAnswersbyid,
 *     setSelectedAnswersbyid
 *   }
 */

function IntegerType({ Input }) {
  const {
    currentQuestion,
    currentQuestionIndex,
    selectedAnswers,
    setSelectedAnswers,
    selectedAnswersbyid,
    setSelectedAnswersbyid,
  } = Input;
  const handleNoChange = (e) => {
    const newSelectedAnswers = [...selectedAnswers];
    newSelectedAnswers[currentQuestionIndex] = e.target.value;
    setSelectedAnswers(newSelectedAnswers);
    const newSelectedAnswersbyid = [...selectedAnswersbyid];
    newSelectedAnswersbyid[currentQuestion.id] = e.target.value;
    setSelectedAnswersbyid(newSelectedAnswersbyid);
  };

  return (
    <div className="space-y-4">
      <input
        type="number"
        className="w-full border border-[#d9d9d9] p-4 rounded-md text-[20px] text-[#2f2f68] focus:border-[#5e2f7c] focus:outline-none"
        placeholder="Type your answer here..."
        value={selectedAnswers[currentQuestionIndex] || ""}
        onChange={handleNoChange}
      />
    </div>
  );
}

export default IntegerType;
