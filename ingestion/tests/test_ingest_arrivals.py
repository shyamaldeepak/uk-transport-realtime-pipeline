import ingest_arrivals as mod


def test_stop_points_falls_back_to_default_when_env_unset(monkeypatch):
    monkeypatch.delenv("TFL_STOP_POINTS", raising=False)
    assert mod.stop_points() == mod.DEFAULT_STOP_POINTS


def test_stop_points_parses_comma_separated_env_override(monkeypatch):
    monkeypatch.setenv("TFL_STOP_POINTS", "940GZZLUKSX,940GZZLUOXC")
    assert mod.stop_points() == {
        "940GZZLUKSX": "940GZZLUKSX",
        "940GZZLUOXC": "940GZZLUOXC",
    }


def test_stop_points_ignores_empty_env_value(monkeypatch):
    monkeypatch.setenv("TFL_STOP_POINTS", "")
    assert mod.stop_points() == mod.DEFAULT_STOP_POINTS
