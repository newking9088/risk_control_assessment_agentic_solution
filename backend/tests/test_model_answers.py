"""What happens when the model skips a question, answers oddly, or does not answer."""

import time
from unittest.mock import AsyncMock, patch

import pytest

from app.errors import ModelUnavailableError
from app.services import qa_engine
from app.services.parallel import run_all

QUESTIONS = [
    {"id": f"AUP-{n}", "category": "channel", "text": "?", "criteria": "", "triggers_if_yes": []}
    for n in range(3)
]


def _ask(reply):
    with patch.object(qa_engine, "respond_json", return_value=reply):
        return qa_engine._answer_questions(QUESTIONS, "", "")


def test_a_skipped_question_counts_as_yes_and_is_flagged():
    answers = _ask([{"question_id": "AUP-0", "answer": "no", "evidence": "None are used."}])
    assert [a["answer"] for a in answers] == ["no", "yes", "yes"]
    assert [a["conflict_flagged"] for a in answers] == [False, True, True]


def test_an_answer_that_is_not_yes_or_no_counts_as_yes():
    answers = _ask([{"question_id": "AUP-0", "answer": "N/A"}, "not an object"])
    assert answers[0]["answer"] == "yes" and answers[0]["assumed"]


def test_a_repeated_answer_is_counted_once():
    answers = _ask([{"question_id": "AUP-0", "answer": "no"}] * 2)
    assert len(answers) == len(QUESTIONS)


async def test_no_answers_at_all_is_an_error_not_a_questionnaire():
    with (
        patch.object(qa_engine, "get_ao_snapshot", AsyncMock(return_value={"ao_summary": "x"})),
        patch.object(qa_engine, "select_ao_chunks", AsyncMock(return_value=[])),
        patch.object(qa_engine, "save_qa_profile", AsyncMock()) as save,
        patch.object(qa_engine, "respond_json", return_value={}),
        pytest.raises(ModelUnavailableError),
    ):
        await qa_engine.run_qa_engine("a", "t")
    save.assert_not_called()


async def test_model_calls_run_side_by_side_and_keep_their_order():
    def slow(n):
        time.sleep(0.2)
        return n

    start = time.monotonic()
    assert await run_all(slow, range(5)) == [0, 1, 2, 3, 4]
    assert time.monotonic() - start < 0.9
