import ingest_line_status as mod

# The eleven lines that make up the real London Underground. Regression
# guard for the bug where DEFAULT_LINES silently omitted
# hammersmith-city: dim_lines (built from this list) never learned about
# a line that arrivals data legitimately referenced, and the
# fct_arrivals -> dim_lines relationships test failed on every
# dbt_transform run for ~30 hours before it was caught.
REAL_LONDON_UNDERGROUND_LINES = {
    "bakerloo",
    "central",
    "circle",
    "district",
    "hammersmith-city",
    "jubilee",
    "metropolitan",
    "northern",
    "piccadilly",
    "victoria",
    "waterloo-city",
}


def test_default_lines_cover_the_full_underground_network():
    assert set(mod.DEFAULT_LINES) == REAL_LONDON_UNDERGROUND_LINES


def test_lines_falls_back_to_default_when_env_unset(monkeypatch):
    monkeypatch.delenv("TFL_LINES", raising=False)
    assert mod.lines() == mod.DEFAULT_LINES


def test_lines_parses_comma_separated_env_override(monkeypatch):
    monkeypatch.setenv("TFL_LINES", "victoria,central")
    assert mod.lines() == ["victoria", "central"]


def test_lines_ignores_empty_env_value(monkeypatch):
    monkeypatch.setenv("TFL_LINES", "")
    assert mod.lines() == mod.DEFAULT_LINES
