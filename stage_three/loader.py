"""Load and validate quiz questions from a JSON file."""

import json

LABELS = ["A", "B", "C", "D"]
DIFFICULTIES = ["easy", "medium", "hard"]
FIELDS = ["question", "options", "correct_answer", "difficulty"]


class QuizDataError(Exception):
    pass


def load_questions(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError as e:
        raise QuizDataError(f"Cannot read question file {path}: {e}")
    except json.JSONDecodeError as e:
        raise QuizDataError(f"Question file {path} is not valid JSON: {e}")

    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        raise QuizDataError("Question file must contain a 'questions' list")
    questions = data["questions"]
    if len(questions) < 5:
        raise QuizDataError("The quiz must have at least 5 questions")

    for number, q in enumerate(questions, start=1):
        validate_question(q, number)
    return questions


def validate_question(q, number):
    if not isinstance(q, dict):
        raise QuizDataError(f"Question {number} must be an object")
    for field in FIELDS:
        if field not in q:
            raise QuizDataError(f"Question {number} is missing '{field}'")
    if not isinstance(q["question"], str) or not q["question"].strip():
        raise QuizDataError(f"Question {number} has no question text")
    if not isinstance(q["options"], dict) or sorted(q["options"]) != LABELS:
        raise QuizDataError(f"Question {number} must have exactly four options A-D")
    if q["correct_answer"] not in LABELS:
        raise QuizDataError(f"Question {number} has an invalid correct_answer")
    if q["difficulty"] not in DIFFICULTIES:
        raise QuizDataError(f"Question {number} has an unsupported difficulty")
