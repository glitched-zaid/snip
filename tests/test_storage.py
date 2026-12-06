from snip.storage import Storage


def test_add_is_idempotent():
    s = Storage(":memory:")
    a = s.add("https://example.com")
    b = s.add("https://example.com")
    assert a["code"] == b["code"]


def test_get_and_clicks():
    s = Storage(":memory:")
    rec = s.add("https://example.com")
    assert s.get(rec["code"])["url"] == "https://example.com"
    assert s.record_click(rec["code"])["clicks"] == 1
    assert s.record_click(rec["code"])["clicks"] == 2


def test_unknown_and_malformed_codes():
    s = Storage(":memory:")
    assert s.get("zzzzzz") is None
    assert s.get("bad-code") is None
    assert s.record_click("zzzzzz") is None


def test_top_orders_by_clicks():
    s = Storage(":memory:")
    a = s.add("https://a.example")
    b = s.add("https://b.example")
    s.record_click(b["code"])
    assert [r["url"] for r in s.top()] == ["https://b.example", "https://a.example"]
