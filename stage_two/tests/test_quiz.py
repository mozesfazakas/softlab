import pytest

from quiz import calculate_weighted_score, is_correct_answer, show_question

QUESTION = {
    "question": "What is the capital of France?",
    "options": {"A": "Berlin", "B": "Paris", "C": "Rome", "D": "Madrid"},
    "correct_answer": "B",
    "difficulty": "easy",
}


@pytest.mark.parametrize("answer", ["B", "b", " b ", "\tB\n"])
def test_correct_answer_is_normalized(answer):
    assert is_correct_answer(answer, "B")


@pytest.mark.parametrize("answer", ["", "  ", "A", "E", "Paris", "bb"])
def test_wrong_blank_or_invalid_answer_is_incorrect(answer):
    assert not is_correct_answer(answer, "B")


def test_show_question_prints_all_four_options():
    output = []
    show_question(1, QUESTION, output.append)
    text = "\n".join(output)
    assert "Question 1: What is the capital of France?" in text
    for line in ["A) Berlin", "B) Paris", "C) Rome", "D) Madrid"]:
        assert line in text


def q(difficulty):
    return dict(QUESTION, difficulty=difficulty)


@pytest.mark.parametrize(("difficulty", "weight"), [("easy", 1), ("medium", 2), ("hard", 3)])
def test_each_difficulty_weight(difficulty, weight):
    assert calculate_weighted_score([q(difficulty)], [True]) == (weight, weight, 100)


def test_incorrect_answers_earn_nothing():
    assert calculate_weighted_score([q("hard"), q("easy")], [False, False]) == (0, 4, 0)


def test_mixed_score_and_rounded_percentage():
    questions = [q("easy"), q("medium"), q("hard")]
    # 1 + 2 of 6 -> 50%
    assert calculate_weighted_score(questions, [True, True, False]) == (3, 6, 50)
    # 2 of 6 -> 33.3% -> 33
    assert calculate_weighted_score(questions, [False, True, False]) == (2, 6, 33)
    # 4 of 6 -> 66.7% -> 67
    assert calculate_weighted_score(questions, [True, False, True]) == (4, 6, 67)


def test_percentage_half_rounds_up():
    # 1 of 8 -> 12.5% -> 13 (not banker's rounding)
    questions = [q("easy"), q("easy"), q("hard"), q("hard")]
    assert calculate_weighted_score(questions, [True, False, False, False]) == (1, 8, 13)


def test_play_quiz_from_file(tmp_path):
    import json
    from unittest.mock import Mock

    from quiz import play_quiz

    questions = [q("easy"), q("easy"), q("medium"), q("hard"), q("hard")]
    path = tmp_path / "quiz.json"
    path.write_text(json.dumps({"questions": questions}))
    answers = Mock(side_effect=[" b ", "A", "", "b", "x"])
    output = []

    result = play_quiz(path, input_fn=answers, output_fn=output.append)

    assert answers.call_count == 5
    text = "\n".join(output)
    assert text.count("What is the capital of France?") == 5
    assert "Correct!" in text
    assert "Not quite. The correct answer is B) Paris." in text
    assert "You got 2 out of 5 questions correct." in text
    assert "Weighted score: 4 out of 10 (40%)" in text
    assert result == (2, 5, 4, 10, 40)


def test_main_reports_bad_file(tmp_path, capsys):
    from quiz import main

    assert main(tmp_path / "missing.json") == 1
    assert "Cannot read" in capsys.readouterr().out
