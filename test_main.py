import argparse
import sys
from unittest.mock import Mock

import pytest

import main
from scripts import evaluate, fetch, star, subscribe


@pytest.mark.parametrize(("failed_stage", "expected_calls"), [("fetch", ["fetch"]), ("evaluate", ["fetch", "evaluate"])])
def test_failed_stage_stops_cycle(monkeypatch, failed_stage, expected_calls):
    calls = []
    original_argv = sys.argv

    def stage(name):
        def run():
            calls.append(name)
            return 2 if name == failed_stage else 0
        return run

    for module in (fetch, evaluate, subscribe, star):
        monkeypatch.setattr(module, "main", stage(module.__name__.split(".")[-1]))
    connect = Mock()
    monkeypatch.setattr(main.db, "connect", connect)
    args = argparse.Namespace(count=None, subscribe_threshold=None, star_threshold=None,
                              window_hours=None, evaluate_limit=None, dry_run=True)
    settings = dict(fetch_count=5, subscribe_threshold=14, star_threshold=16, window_hours=24)

    assert main.run_cycle(args, settings) == 2
    assert calls == expected_calls
    assert sys.argv is original_argv
    connect.assert_not_called()


def test_cli_propagates_cycle_exit_code(monkeypatch):
    monkeypatch.setattr(main, "parse_args", lambda: argparse.Namespace(infinite=False))
    monkeypatch.setattr(main, "load_settings", lambda _: {})
    monkeypatch.setattr(main, "run_cycle", lambda *_: 2)
    assert main.main() == 2


def test_evaluate_reports_when_all_pending_repos_fail(monkeypatch, tmp_path):
    settings = {
        "db_path": str(tmp_path / "entries.sqlite"),
        "repo_dir": str(tmp_path / "checkout"),
        "ollama_model": "fixture",
        "clone_depth": 1,
        "github_token": "fixture",
    }
    conn = main.db.connect(settings["db_path"])
    try:
        main.db.insert_repo(conn, "alice/demo", "alice", "https://example.com/demo.git", "")
    finally:
        conn.close()
    monkeypatch.setattr(evaluate, "parse_args", lambda: argparse.Namespace(limit=None))
    monkeypatch.setattr(evaluate, "load_settings", lambda _: settings)
    monkeypatch.setattr(evaluate.ollama, "ensure_available", Mock())
    monkeypatch.setattr(evaluate.digest, "clone", lambda *_: (False, "fixture clone failure"))

    assert evaluate.main() == 1
