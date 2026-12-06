from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_events_have_sources() -> None:
    events = yaml.safe_load((ROOT / "data/reference/events.yaml").read_text())["events"]
    assert events
    for e in events:
        assert e["sources"], e["id"]
        assert all(s["url"].startswith("https://") for s in e["sources"]), e["id"]
