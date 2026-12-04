"""Stage 3 quiz: rounds, shuffling, timing and adaptive weights."""

import random
import sys
import time
from pathlib import Path

from loader import QuizDataError, load_questions

DEFAULT_FILE = Path(__file__).resolve().parent.parent / "quiz_questions.json"


def shuffle_questions(questions, rng=random):
    shuffled = list(questions)
    rng.shuffle(shuffled)
    return shuffled


def is_correct_answer(answer, correct_answer):
    return answer.strip().upper() == correct_answer


def ask_question(number, question, input_fn=input, output_fn=print, clock=time.monotonic):
    """Show one question, read an answer and return (correct, elapsed seconds)."""
    output_fn(f"\nQuestion {number}: {question['question']}")
    for label, text in question["options"].items():
        output_fn(f"{label}) {text}")
    start = clock()
    answer = input_fn("Your answer: ")
    elapsed = clock() - start
    correct = is_correct_answer(answer, question["correct_answer"])
    if correct:
        output_fn("Correct!")
    else:
        label = question["correct_answer"]
        output_fn(f"Not quite. The correct answer is {label}) {question['options'][label]}.")
    return correct, elapsed


def average_time(records):
    return sum(r["time"] for r in records) / len(records)


def fast_correct_questions(records):
    """Questions answered correctly in strictly less than the round average."""
    average = average_time(records)
    return [r["question"] for r in records if r["correct"] and r["time"] < average]


MIN_QUESTIONS = 5


def update_pool(pool, eligible):
    """Retire eligible questions while at least five questions stay in the pool."""
    new_pool = list(pool)
    for question in eligible:
        if len(new_pool) - 1 >= MIN_QUESTIONS:
            new_pool.remove(question)
    return new_pool


WEIGHTS = {"easy": 1, "medium": 2, "hard": 3}
SLOW_SECONDS = 10


def next_weights(records):
    """Weights for the next round, keyed by question text."""
    weights = {}
    for r in records:
        weight = WEIGHTS[r["question"]["difficulty"]]
        if not r["correct"] or r["time"] >= SLOW_SECONDS:
            weight += 1
        weights[r["question"]["question"]] = weight
    return weights


def score_round(records, weights):
    """Return (correct count, earned points, max points, rounded percentage)."""
    correct_count = 0
    earned = 0
    maximum = 0
    for r in records:
        q = r["question"]
        weight = weights.get(q["question"], WEIGHTS[q["difficulty"]])
        maximum += weight
        if r["correct"]:
            correct_count += 1
            earned += weight
    percent = int(earned * 100 / maximum + 0.5) if maximum else 0
    return correct_count, earned, maximum, percent


def play_round(questions, weights, input_fn=input, output_fn=print, clock=time.monotonic, rng=random):
    """Play one shuffled round and return the per-question records."""
    records = []
    for number, question in enumerate(shuffle_questions(questions, rng), start=1):
        correct, elapsed = ask_question(number, question, input_fn, output_fn, clock)
        records.append({"question": question, "correct": correct, "time": elapsed})
    correct_count, earned, maximum, percent = score_round(records, weights)
    output_fn(f"\nYou got {correct_count} out of {len(records)} questions correct.")
    output_fn(f"Weighted score: {earned} out of {maximum} ({percent}%)")
    return records


def play_game(questions, input_fn=input, output_fn=print, clock=time.monotonic, rng=random):
    """Play rounds until the player declines. Returns the records of every round."""
    output_fn("Welcome to the quiz!")
    pool = list(questions)
    weights = {}  # first round: plain difficulty weights
    rounds = []
    while True:
        records = play_round(pool, weights, input_fn, output_fn, clock, rng)
        rounds.append(records)
        answer = input_fn("\nPlay again? (y/n): ")
        if answer.strip().lower() not in ("y", "yes"):
            break
        pool = update_pool(pool, fast_correct_questions(records))
        weights = next_weights(records)
    output_fn("Thanks for playing!")
    return rounds


def main(path=DEFAULT_FILE, input_fn=input, output_fn=print):
    try:
        questions = load_questions(path)
    except QuizDataError as e:
        output_fn(f"Error: {e}")
        return 1
    play_game(questions, input_fn, output_fn)
    return 0


if __name__ == "__main__":
    sys.exit(main())
