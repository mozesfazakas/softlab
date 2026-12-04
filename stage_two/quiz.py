"""Stage 2 quiz: questions are loaded from a JSON file."""

import sys
from pathlib import Path

from loader import QuizDataError, load_questions

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "quiz_questions.json"


def is_correct_answer(answer, correct_answer):
    return answer.strip().upper() == correct_answer


def show_question(number, question, output_fn=print):
    output_fn(f"\nQuestion {number}: {question['question']}")
    for label, text in question["options"].items():
        output_fn(f"{label}) {text}")


WEIGHTS = {"easy": 1, "medium": 2, "hard": 3}


def calculate_weighted_score(questions, results):
    """Return (earned points, maximum points, rounded percentage)."""
    earned = 0
    maximum = 0
    for question, correct in zip(questions, results):
        weight = WEIGHTS[question["difficulty"]]
        maximum += weight
        if correct:
            earned += weight
    percent = int(earned * 100 / maximum + 0.5) if maximum else 0
    return earned, maximum, percent


def play_quiz(path=DEFAULT_FILE, input_fn=input, output_fn=print):
    questions = load_questions(path)
    output_fn("Welcome to the quiz!")
    results = []
    for number, question in enumerate(questions, start=1):
        show_question(number, question, output_fn)
        answer = input_fn("Your answer: ")
        correct = is_correct_answer(answer, question["correct_answer"])
        results.append(correct)
        if correct:
            output_fn("Correct!")
        else:
            label = question["correct_answer"]
            output_fn(f"Not quite. The correct answer is {label}) {question['options'][label]}.")

    correct_count = sum(results)
    earned, maximum, percent = calculate_weighted_score(questions, results)
    output_fn(f"\nYou got {correct_count} out of {len(questions)} questions correct.")
    output_fn(f"Weighted score: {earned} out of {maximum} ({percent}%)")
    return correct_count, len(questions), earned, maximum, percent


def main(path=DEFAULT_FILE):
    try:
        play_quiz(path)
    except QuizDataError as e:
        print(f"Error: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
