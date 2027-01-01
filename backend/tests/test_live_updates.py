"""The streams that keep open pages up to date."""

import asyncio
import uuid

from app.infra import live, redis_client


class OpenPage:
    async def is_disconnected(self) -> bool:
        return False


def test_a_stream_rests_until_a_message_arrives():
    async def read() -> tuple[list[str], str]:
        await redis_client.init_redis()
        channel = f"test:{uuid.uuid4()}"
        stream = live.events(OpenPage(), channel)  # type: ignore[arg-type]
        early = [await anext(stream)]
        waiting = asyncio.ensure_future(anext(stream))
        done, _ = await asyncio.wait([waiting], timeout=0.5)
        if done:  # the reply to the subscription itself
            early.append(waiting.result())
            waiting = asyncio.ensure_future(anext(stream))
            done, _ = await asyncio.wait([waiting], timeout=0.5)
        assert not done, "the stream sends without a pause"
        await redis_client.get_redis().publish(channel, '{"type": "assessmentUpdated"}')
        message = await asyncio.wait_for(waiting, 2)
        await stream.aclose()  # type: ignore[attr-defined]
        await redis_client.close_redis()
        return early, message

    early, message = asyncio.run(read())
    assert "connected" in early[0]
    assert "assessmentUpdated" in message


def test_the_stream_of_an_unknown_assessment_is_refused(test_client):
    assert test_client.get(f"/api/v1/assessments/{uuid.uuid4()}/events").status_code == 404
