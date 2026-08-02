from tfl_client import BASE_URL, TflClient


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, payload):
        self._payload = payload
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        return FakeResponse(self._payload)


def make_client(app_key, payload=None):
    client = TflClient(app_key=app_key)
    client.session = FakeSession(payload if payload is not None else [])
    return client


def test_app_key_is_added_to_query_params_when_present():
    client = make_client(app_key="secret123")
    client.arrivals("940GZZLUKSX")
    assert client.session.calls[0]["params"]["app_key"] == "secret123"


def test_app_key_is_omitted_when_not_configured():
    client = make_client(app_key="")
    client.arrivals("940GZZLUKSX")
    assert "app_key" not in client.session.calls[0]["params"]


def test_arrivals_calls_the_correct_stop_point_path():
    client = make_client(app_key="")
    client.arrivals("940GZZLUKSX")
    assert client.session.calls[0]["url"] == f"{BASE_URL}/StopPoint/940GZZLUKSX/Arrivals"


def test_line_status_joins_multiple_line_ids_with_commas():
    client = make_client(app_key="")
    client.line_status(["victoria", "central"])
    assert client.session.calls[0]["url"] == f"{BASE_URL}/Line/victoria,central/Status"


def test_arrivals_returns_the_parsed_json_payload():
    client = make_client(app_key="", payload=[{"id": "1"}])
    assert client.arrivals("940GZZLUKSX") == [{"id": "1"}]
