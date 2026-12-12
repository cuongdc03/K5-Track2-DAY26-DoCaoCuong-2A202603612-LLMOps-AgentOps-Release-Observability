import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lab.canary import StickyRouter  # noqa: E402


def _canary_session(r: StickyRouter) -> str:
    return next(f"s{i}" for i in range(10000) if r.bucket(f"s{i}") < 5)


def test_session_keeps_cohort_when_percent_changes():
    r = StickyRouter()
    sessions = [f"s{i}" for i in range(300)]
    r.set_percent(5)
    first = {s: r.assign(s) for s in sessions}
    for pct in (25, 50, 0):
        r.set_percent(pct)
        assert {s: r.assign(s) for s in sessions} == first  # không bốc thăm lại mỗi lượt


def test_abort_drains_open_canary_but_new_sessions_go_stable():
    r = StickyRouter()
    r.set_percent(100)
    sid = _canary_session(r)
    assert r.assign(sid) == "canary"
    r.assign("other")
    assert sid in r.abort()
    assert r.assign(sid) == "canary"          # session đang mở được drain, không bị đổi giữa chừng
    assert r.assign("brand-new") == "stable"  # session mới sau abort về stable
    assert r.abort() == sorted(r.abort())


def test_end_session_releases_assignment():
    r = StickyRouter()
    r.set_percent(100)
    r.assign("a")
    r.end_session("a")
    r.set_percent(0)
    assert r.assign("a") == "stable"
