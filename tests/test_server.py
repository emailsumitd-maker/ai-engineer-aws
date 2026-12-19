import pytest

from aie import server


def test_missing_settings_stop_the_start_up(monkeypatch):
    for name in ("COGNITO_REGION", "COGNITO_POOL_ID", "COGNITO_CLIENT_ID"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(SystemExit, match="COGNITO_REGION"):
        server.make_app()


def test_app_is_built_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("COGNITO_REGION", "eu-north-1")
    monkeypatch.setenv("COGNITO_POOL_ID", "eu-north-1_TEST")
    monkeypatch.setenv("COGNITO_CLIENT_ID", "c1")
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.example, https://b.example")
    monkeypatch.setenv("TICKET_FILE", str(tmp_path / "t.jsonl"))
    assert server.make_app() is not None


def test_unknown_runner_is_refused(monkeypatch):
    monkeypatch.setenv("RUNNER", "magic")
    with pytest.raises(SystemExit, match="offline or live"):
        server.make_runner()


def test_keep_alive_is_longer_than_the_load_balancer_idle_timeout():
    assert server.KEEP_ALIVE_SECONDS > 300
