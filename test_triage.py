from types import SimpleNamespace

import httpx2
import openai
import pytest

import triage

GOOD = triage.Triage(category="login", priority="high", reply="Hi!")


def fake_client(*outcomes):
    """A pretend API that gives each outcome in order."""
    steps = iter(outcomes)

    def parse(**kwargs):
        step = next(steps)
        if isinstance(step, Exception):
            raise step
        return SimpleNamespace(output_parsed=step)

    return SimpleNamespace(responses=SimpleNamespace(parse=parse))


def timeout():
    return openai.APITimeoutError(request=httpx2.Request("POST", "http://test"))


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(triage.time, "sleep", lambda seconds: None)


def test_returns_result():
    assert triage.triage_ticket(fake_client(GOOD), "help") == GOOD


def test_retries_after_timeout():
    assert triage.triage_ticket(fake_client(timeout(), GOOD), "help") == GOOD


def test_gives_up_after_max_tries():
    client = fake_client(*[timeout() for _ in range(triage.MAX_TRIES)])
    with pytest.raises(openai.APITimeoutError):
        triage.triage_ticket(client, "help")
