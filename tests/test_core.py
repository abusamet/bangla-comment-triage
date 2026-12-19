import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from bangla_comment_triage import (detect_language, summarize, to_csv,
                                   triage_batch, triage_comment)

PRODUCT = {"name": "Cotton Panjabi", "price_bdt": 1250, "delivery_charge_bdt": 70}


@pytest.mark.parametrize("text,intent", [
    ("dam koto?", "price"), ("দাম কত?", "price"), ("price please", "price"),
    ("1 ta nibo, order confirm korun", "order"), ("আমি নিতে চাই", "order"),
    ("delivery charge koto, kotodin lagbe?", "delivery"),
    ("COD hobe? bkash ache?", "payment"), ("সাইজ XL আছে কি?", "size_stock"),
    ("product ta kharap, refund chai", "complaint"),
    ("size bodli korte chai, ferot dibo", "return_exchange"),
    ("earn money free https://example.com", "spam"),
    ("onno page e kom dame pawa jay", "competitor"),
    ("khub shundor!", "praise"), ("hello vai", "other"),
])
def test_intents(text, intent):
    assert triage_comment(text).intent == intent


def test_language_detection():
    assert detect_language("দাম কত?") == "bn"
    assert detect_language("dam koto vai?") == "banglish"
    assert detect_language("what is the price?") == "en"


def test_price_draft_uses_only_supplied_facts():
    with_price = triage_comment("dam koto?", PRODUCT)
    assert "৳1250" in with_price.reply_draft
    without = triage_comment("dam koto?")
    assert "[price]" in without.reply_draft and "1250" not in without.reply_draft


def test_delivery_draft_placeholder():
    assert "[delivery charge]" in triage_comment("delivery charge?").reply_draft
    assert "৳70" in triage_comment("delivery charge?", PRODUCT).reply_draft


def test_priority_and_human_flags():
    assert triage_comment("refund chai, kharap product").priority == "P1"
    assert triage_comment("refund chai").needs_human is True
    assert triage_comment("dam koto?").priority == "P2"
    assert triage_comment("earn money https://x.example").priority == "hide"
    assert triage_comment("earn money https://x.example").reply_draft == ""


def test_signals_explain_decision():
    r = triage_comment("dam koto, delivery charge shoho?")
    assert r.intent == "price" and "delivery" in r.secondary_intents
    assert any(s.startswith("price:") for s in r.signals)


def test_empty_raises():
    with pytest.raises(ValueError):
        triage_comment("   ")


def test_batch_queue_order_sla_and_repeat():
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    rows = [
        {"comment": "dam koto?", "author": "Rahim", "created_at": "2026-12-19T11:00:00Z"},
        {"comment": "refund chai, product kharap", "author": "Karim",
         "created_at": "2026-12-19T01:00:00Z"},
        {"comment": "delivery charge koto?", "author": "Rahim",
         "created_at": "2026-12-19T11:30:00Z"},
        {"comment": "", "author": "Nobody"},
    ]
    items = triage_batch(rows, PRODUCT, now=now, sla_hours=4)
    assert len(items) == 3
    assert items[0]["intent"] == "complaint" and items[0]["sla_breached"] is True
    assert items[0]["age_hours"] == 11.0
    assert any(i["repeat_commenter"] for i in items if i["author"] == "Rahim")


def test_summary_and_csv():
    items = triage_batch([{"comment": "dam koto?"}, {"comment": "price?"},
                          {"comment": "1 ta nibo"}])
    s = summarize(items)
    assert s["total"] == 3 and s["by_intent"]["price"] == 2
    assert "put the price in the post" in s["hint"]
    csv_text = to_csv(items)
    assert csv_text.splitlines()[0].startswith("priority,intent")
    assert "price" in csv_text
