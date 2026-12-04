import json
import random

import pytest

from unittest.mock import Mock

from quiz import (
    ask_question,
    average_time,
    fast_correct_questions,
    main,
    next_weights,
    play_game,
    play_round,
    score_round,
    shuffle_questions,
    update_pool,
)


def make_q(n, difficulty="easy"):
    return {
        "question": f"Question {n}?",
        "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
        "correct_answer": "A",
        "difficulty": difficulty,
    }


POOL = [make_q(n) for n in range(8)]


def test_shuffle_contains_every_question_once():
    result = shuffle_questions(POOL, random.Random(1))
    assert sorted(q["question"] for q in result) == sorted(q["question"] for q in POOL)
    assert len(result) == len(POOL)


def test_shuffle_changes_order_and_keeps_pool_intact():
    original = list(POOL)
    result = shuffle_questions(POOL, random.Random(1))
    assert result != POOL
    assert POOL == original


@pytest.mark.parametrize(("answer", "correct"), [(" a ", True), ("B", False), ("", False), ("zz", False)])
def test_ask_question_records_elapsed_time(answer, correct):
    clock = Mock(side_effect=[100.0, 104.5])
    output = []
    result = ask_question(1, make_q(1), Mock(return_value=answer), output.append, clock)
    assert result == (correct, 4.5)


def test_timer_starts_after_choices_are_shown():
    output = []
    seen = []

    def clock():
        seen.append(len(output))
        return 0.0

    ask_question(1, make_q(1), Mock(return_value="A"), output.append, clock)
    # first clock read happens after the question + 4 options were printed
    assert seen[0] == 5


def rec(n, correct, seconds):
    return {"question": make_q(n), "correct": correct, "time": seconds}


def test_average_includes_incorrect_answers():
    records = [rec(0, True, 2.0), rec(1, False, 4.0), rec(2, False, 9.0)]
    assert average_time(records) == 5.0


def test_only_correct_and_strictly_faster_answers_are_fast():
    records = [
        rec(0, True, 2.0),   # correct and fast -> eligible
        rec(1, False, 1.0),  # fast but wrong
        rec(2, True, 4.0),   # equal to average -> not eligible
        rec(3, True, 9.0),   # slow
    ]
    # average = 16 / 4 = 4.0
    fast = fast_correct_questions(records)
    assert [q["question"] for q in fast] == ["Question 0?"]


def test_pool_removes_eligible_when_enough_remain():
    pool = [make_q(n) for n in range(8)]
    new_pool = update_pool(pool, [pool[0], pool[3]])
    assert len(new_pool) == 6
    assert pool[0] not in new_pool and pool[3] not in new_pool


def test_pool_removal_leaving_exactly_five_is_allowed():
    pool = [make_q(n) for n in range(6)]
    assert len(update_pool(pool, [pool[2]])) == 5


def test_pool_never_drops_below_five():
    pool = [make_q(n) for n in range(7)]
    new_pool = update_pool(pool, pool[:4])
    assert len(new_pool) == 5
    # the last two eligible questions had to stay in the pool
    assert pool[2] in new_pool and pool[3] in new_pool


def test_pool_of_five_keeps_everything():
    pool = [make_q(n) for n in range(5)]
    assert update_pool(pool, [pool[0]]) == pool


def test_next_weights():
    records = [
        {"question": make_q(0, "easy"), "correct": True, "time": 3.0},     # normal -> 1
        {"question": make_q(1, "medium"), "correct": False, "time": 3.0},  # missed -> 3
        {"question": make_q(2, "hard"), "correct": True, "time": 10.0},    # slow (=10) -> 4
        {"question": make_q(3, "easy"), "correct": False, "time": 25.0},   # missed and slow -> 2
        {"question": make_q(4, "medium"), "correct": True, "time": 9.99},  # normal -> 2
    ]
    assert next_weights(records) == {
        "Question 0?": 1,
        "Question 1?": 3,
        "Question 2?": 4,
        "Question 3?": 2,
        "Question 4?": 2,
    }


class NoShuffle:
    def shuffle(self, items):
        pass


def test_score_round_uses_given_weights():
    records = [rec(0, True, 1.0), rec(1, False, 1.0), rec(2, True, 1.0)]
    weights = {"Question 0?": 2, "Question 1?": 4}  # Question 2 falls back to easy = 1
    # earned 2 + 1 = 3 of 7 -> 43%
    assert score_round(records, weights) == (2, 3, 7, 43)


def test_play_round_asks_each_question_once_and_shows_results():
    questions = [make_q(n) for n in range(5)]
    answers = Mock(side_effect=["a", "b", " A ", "", "a"])
    clock = Mock(side_effect=[0, 1, 0, 2, 0, 3, 0, 4, 0, 5])
    output = []

    records = play_round(questions, {"Question 0?": 3}, answers, output.append, clock, NoShuffle())

    assert answers.call_count == 5
    assert [r["correct"] for r in records] == [True, False, True, False, True]
    assert [r["time"] for r in records] == [1, 2, 3, 4, 5]
    text = "\n".join(output)
    # weights: Q0=3, others easy=1 -> earned 3+1+1 = 5 of 7 -> 71%
    assert "You got 3 out of 5 questions correct." in text
    assert "Weighted score: 5 out of 7 (71%)" in text


def test_game_ends_when_player_declines():
    questions = [make_q(n) for n in range(5)]
    answers = Mock(side_effect=["a"] * 5 + ["n"])
    clock = Mock(side_effect=[0, 1] * 5)

    rounds = play_game(questions, answers, Mock(), clock, NoShuffle())

    assert len(rounds) == 1
    assert answers.call_count == 6


def test_replay_uses_updated_pool_and_weights():
    questions = [make_q(n) for n in range(6)]
    # round 1: Q0 fast+correct, Q1 wrong, Q2 slow (12s), Q3-Q5 correct at 4s
    # average = 28 / 6 = 4.67 -> Q0, Q3, Q4, Q5 eligible, but only one may go
    round1 = ["a", "b", "a", "a", "a", "a"]
    round2 = ["a"] * 5
    answers = Mock(side_effect=round1 + ["y"] + round2 + ["no"])
    clock = Mock(side_effect=[0, 1, 0, 3, 0, 12, 0, 4, 0, 4, 0, 4] + [0, 1] * 5)
    output = []

    rounds = play_game(questions, answers, output.append, clock, NoShuffle())

    assert len(rounds) == 2
    second = [r["question"]["question"] for r in rounds[1]]
    assert second == ["Question 1?", "Question 2?", "Question 3?", "Question 4?", "Question 5?"]
    text = "\n".join(output)
    assert text.count("Welcome") == 1
    # round 2 weights: Q1 missed -> 2, Q2 slow -> 2, Q3-Q5 -> 1
    assert "Weighted score: 7 out of 7 (100%)" in text
    assert text.strip().endswith("Thanks for playing!")


def test_main_loads_file_and_plays(tmp_path):
    path = tmp_path / "quiz.json"
    path.write_text(json.dumps({"questions": [make_q(n) for n in range(5)]}))
    answers = Mock(side_effect=["a"] * 5 + ["n"])
    output = []

    assert main(path, answers, output.append) == 0
    assert "You got 5 out of 5 questions correct." in "\n".join(output)


def test_main_reports_bad_file(tmp_path):
    output = []
    assert main(tmp_path / "missing.json", Mock(), output.append) == 1
    assert "Cannot read" in output[0]
