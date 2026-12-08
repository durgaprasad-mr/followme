from libs import db


def test_insert_is_idempotent(tmp_path):
    conn = db.connect(str(tmp_path / "entries.sqlite"))
    try:
        args = ("alice/demo", "alice", "https://example.com/demo.git",
                "https://example.com/demo")
        assert db.insert_repo(conn, *args)
        assert not db.insert_repo(conn, *args)
        assert db.known_repos(conn) == {"alice/demo"}
        assert db.stats(conn)["total"] == 1
    finally:
        conn.close()


def test_flagged_repository_is_excluded(tmp_path):
    conn = db.connect(str(tmp_path / "entries.sqlite"))
    try:
        for owner in ("alice", "bob"):
            repo = owner + "/demo"
            db.insert_repo(conn, repo, owner, "https://example.com", "")
            db.save_evaluation(conn, repo, 9, 9, "demo",
                               security_flag=owner == "bob")
        assert [r["repo"] for r in db.unstarred_above(conn, 10, 24)] == ["alice/demo"]
        assert [r["profile"] for r in db.unfollowed_above(conn, 10, 24)] == ["alice"]
        assert db.stats(conn)["flagged"] == 1
    finally:
        conn.close()
