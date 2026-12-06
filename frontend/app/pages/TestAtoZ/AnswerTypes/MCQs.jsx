import React from "react";
/**
 * MCQs
 * Multiple Choice, single answer.
 * Option selection updates selectedAnswers (by index) and selectedAnswersbyid (by question ID).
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

function MCQs({ Input }) {
  const {
    currentQuestion,
    currentQuestionIndex,
    selectedAnswers,
    setSelectedAnswers,
    selectedAnswersbyid,
    setSelectedAnswersbyid,
  } = Input;

  const handleOptionSelect = (optionIndex, id) => {
    console.log("Selected optionIndex:", optionIndex, "for Question ID:", id);

    const newSelectedAnswers = [...selectedAnswers];
    newSelectedAnswers[currentQuestionIndex] = optionIndex.toString();
    setSelectedAnswers(newSelectedAnswers);
    console.log("Updated selectedAnswers:", newSelectedAnswers);

    const newSelectedAnswersbyid = [...selectedAnswersbyid];
    newSelectedAnswersbyid[id] = optionIndex.toString();
    setSelectedAnswersbyid(newSelectedAnswersbyid);
    console.log("Updated selectedAnswersbyid:", newSelectedAnswersbyid);
  };

  return (
    <div className="space-y-4">
      {currentQuestion.options && currentQuestion.options.length > 0 ? (
        currentQuestion.options.map((option, optionIndex) => {
          const isSelected =
            selectedAnswers[currentQuestionIndex] === optionIndex.toString();

          let bgColor = "bg-white";
          let borderColor = "border-[#d9d9d9]";
          if (isSelected) {
            bgColor = "bg-[#f7ecff]";
            borderColor = "border-[#5e2f7c]";
          }

          return (
            <div
              key={optionIndex}
              className={`w-full ${bgColor} border ${borderColor} p-4 rounded-md cursor-pointer`}
              onClick={() => handleOptionSelect(optionIndex, currentQuestion.id)}
            >
              <span className="font-medium text-[#2f2f68] text-[32px]">
                {option.text}
              </span>
            </div>
          );
        })
      ) : (
        <div className="text-red-500 text-lg">
          ⚠️ No options available for this question.
        </div>
      )}
    </div>
  );
}

export default MCQs;
