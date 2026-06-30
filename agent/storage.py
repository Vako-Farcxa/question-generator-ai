"""Persistent storage for Icebreaker Bomb questions."""

import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "questions.json"


def _load() -> dict:
    if not DATA_PATH.exists():
        return {"questions": []}
    with open(DATA_PATH, encoding="utf-8") as f:
        return json.load(f)


def _save(data: dict) -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def list_questions(category: str | None = None) -> list[dict]:
    questions = _load()["questions"]
    if category:
        questions = [q for q in questions if q["category"].lower() == category.lower()]
    return questions


def add_question(category: str, text: str) -> dict:
    data = _load()
    next_id = max((q["id"] for q in data["questions"]), default=0) + 1
    question = {"id": next_id, "category": category, "text": text}
    data["questions"].append(question)
    _save(data)
    return question


def delete_question(question_id: int) -> dict | None:
    data = _load()
    for i, q in enumerate(data["questions"]):
        if q["id"] == question_id:
            removed = data["questions"].pop(i)
            _save(data)
            return removed
    return None


def get_question(question_id: int) -> dict | None:
    for q in _load()["questions"]:
        if q["id"] == question_id:
            return q
    return None
