import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "new_contributor_alert", Path(__file__).resolve().parents[2] / "scripts" / "new_contributor_alert.py"
)
alert = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(alert)


@pytest.mark.fast
def test_alert_body_names_author_pr_fork_and_maintainers():
    pr = {
        "number": 7,
        "title": "Add thing",
        "html_url": "https://github.com/o/r/pull/7",
        "user": {"login": "newbie"},
        "author_association": "FIRST_TIME_CONTRIBUTOR",
        "head": {"repo": {"full_name": "newbie/r"}},
    }
    body = alert.build_body(pr, ["maint1", "maint2"])
    assert "@newbie" in body
    assert "#7" in body
    assert "`newbie/r`" in body
    assert "@maint1 @maint2" in body
    assert "just approve-new-contributors" in body
