import json

import pytest

from loader import QuizDataError, load_questions


def make_question(**changes):
    q = {
        "question": "What is 1 + 1?",
        "options": {"A": "1", "B": "2", "C": "3", "D": "4"},
        "correct_answer": "B",
        "difficulty": "easy",
    }
    q.update(changes)
    return q


def write_quiz(tmp_path, questions):
    path = tmp_path / "quiz.json"
    path.write_text(json.dumps({"questions": questions}))
    return path


def test_load_valid_file(tmp_path):
    path = write_quiz(tmp_path, [make_question() for _ in range(5)])
    questions = load_questions(path)
    assert len(questions) == 5
    assert questions[0]["correct_answer"] == "B"
    assert questions[0]["difficulty"] == "easy"
    assert questions[0]["options"]["D"] == "4"


def test_missing_file_raises_clear_error(tmp_path):
    with pytest.raises(QuizDataError, match="Cannot read"):
        load_questions(tmp_path / "nope.json")


def test_invalid_json_raises_error(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{not json")
    with pytest.raises(QuizDataError):
        load_questions(path)


def test_fewer_than_five_questions_rejected(tmp_path):
    path = write_quiz(tmp_path, [make_question() for _ in range(4)])
    with pytest.raises(QuizDataError, match="at least 5"):
        load_questions(path)


@pytest.mark.parametrize("field", ["question", "options", "correct_answer", "difficulty"])
def test_missing_field_rejected(tmp_path, field):
    bad = make_question()
    del bad[field]
    path = write_quiz(tmp_path, [make_question() for _ in range(4)] + [bad])
    with pytest.raises(QuizDataError, match=field):
        load_questions(path)


@pytest.mark.parametrize(
    "bad",
    [
        make_question(question=""),
        make_question(options={"A": "1", "B": "2", "C": "3"}),
        make_question(options={"A": "1", "B": "2", "C": "3", "D": "4", "E": "5"}),
        make_question(options={"A": "1", "B": "2", "C": "3", "X": "4"}),
        make_question(correct_answer="E"),
        make_question(difficulty="extreme"),
    ],
)
def test_malformed_question_rejected(tmp_path, bad):
    path = write_quiz(tmp_path, [make_question() for _ in range(4)] + [bad])
    with pytest.raises(QuizDataError):
        load_questions(path)
