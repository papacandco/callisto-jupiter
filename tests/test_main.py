"""CLI exit-code contract: a bad configuration must exit EX_CONFIG (78) so
systemd's RestartPreventExitStatus=78 stops the unit instead of crashlooping."""

import callisto_jupiter.__main__ as main_mod
from callisto_jupiter.__main__ import EX_CONFIG, main


def test_config_error_exits_ex_config(monkeypatch, capsys):
    def boom():
        raise main_mod.ConfigError("no DSN configured")

    monkeypatch.setattr(main_mod, "load_config", boom)
    assert main([]) == EX_CONFIG
    assert "no DSN configured" in capsys.readouterr().err


def test_ex_config_is_78():
    assert EX_CONFIG == 78


class _FakeAgent:
    def __init__(self, drained, flushed):
        self._drained = drained
        self.last_flushed = flushed

    def run_once(self):
        return self._drained


def _once(monkeypatch, drained, flushed):
    import callisto_jupiter.collectors as collectors

    monkeypatch.setattr(main_mod, "load_config", lambda: object())
    monkeypatch.setattr(collectors, "prime_cpu", lambda: None)
    monkeypatch.setattr(main_mod, "Agent", lambda config: _FakeAgent(drained, flushed))
    return main(["--once"])


def test_once_succeeds_when_ingest_accepted_a_batch_even_with_a_backlog_left(monkeypatch):
    # An update after an outage: a batch went through, the backlog is the
    # service's to drain. The installer must not fail on it.
    assert _once(monkeypatch, drained=False, flushed=500) == 0


def test_once_succeeds_when_everything_was_delivered(monkeypatch):
    assert _once(monkeypatch, drained=True, flushed=169) == 0


def test_once_fails_when_ingest_accepted_nothing(monkeypatch):
    assert _once(monkeypatch, drained=False, flushed=0) == 2
