# SPDX-License-Identifier: MIT
# Author: Abu Samet Ibna Haque
"""Explainable triage for Bangla / Banglish / English commerce comments.

Rule-based and offline by design: every classification lists the signals
that fired, reply drafts never invent a price, and nothing is sent
anywhere — a human reviews and replies.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Iterable, Mapping, Optional

INTENTS = (
    "order", "complaint", "return_exchange", "price", "delivery",
    "payment", "size_stock", "spam", "competitor", "praise", "other",
)

# (intent, patterns) — checked in order; first strong match wins, but all
# matched intents are reported as secondary signals.
_RULES: list[tuple[str, list[str]]] = [
    ("spam", [r"https?://", r"www\.", r"\b(free|earn money|inbox me|whatsapp me|telegram|casino|betting|loan offer)\b",
              r"(টাকা আয়|ফ্রি টাকা|লোন নিন)"]),
    ("complaint", [r"\b(bad|worst|fake|fraud|cheat|scam|damaged|broken|wrong product|no reply|not received|refund)\b",
                   r"(খারাপ|ভুয়া|প্রতারণা|ঠক|নষ্ট|ভাঙা|পাইনি|রিফান্ড|জবাব নেই)",
                   r"\b(kharap|vua|bhua|thok|nosto|bhanga|paini|refund)\b"]),
    ("return_exchange", [r"\b(return|exchange|replace|change (the )?size)\b",
                         r"(ফেরত|বদলি|পরিবর্তন)", r"\b(ferot|bodli|poriborton)\b"]),
    ("order", [r"\b(order|buy|book|confirm|nite chai|nibo|kinbo|amar lagbe|ami nibo)\b",
               r"(অর্ডার|নিতে চাই|নিবো|কিনবো|বুক)", r"\b(1|2|3|ek|dui|tin)\s*(ta|টি|টা)\b.*\b(nibo|chai|lagbe|নিবো)\b"]),
    ("price", [r"\b(price|cost|how much|dam|daam|rate)\b", r"(দাম|মূল্য)", r"\bpp\b",
               r"^\s*(koto|কত)\s*\??\s*$"]),
    ("delivery", [r"\b(delivery|deliver|charge|courier|home delivery|kobe pabo|kotodin)\b",
                  r"(ডেলিভারি|চার্জ|কুরিয়ার|কবে পাবো|কতদিন)"]),
    ("payment", [r"\b(cod|cash on delivery|bkash|nagad|rocket|advance|payment|pay)\b",
                 r"(বিকাশ|নগদ|রকেট|অগ্রিম|পেমেন্ট)"]),
    ("size_stock", [r"\b(size|stock|available|colour|color|xl|xxl|medium|large|small)\b",
                    r"(সাইজ|স্টক|আছে কি|কালার|রঙ)", r"\b(ache|ase)\s*(ki|naki)\b"]),
    ("competitor", [r"\b(other page|another page|onno page|cheaper elsewhere|kom dame pawa)\b",
                    r"(অন্য পেজ|কম দামে)"]),
    ("praise", [r"\b(nice|beautiful|great|good|love|awesome|best)\b", r"(সুন্দর|ভালো|দারুণ|অসাধারণ)",
                r"\b(shundor|sundor|bhalo|valo|darun)\b"]),
]

_PRIORITY = {
    "complaint": "P1", "order": "P1", "return_exchange": "P1",
    "price": "P2", "delivery": "P2", "payment": "P2", "size_stock": "P2",
    "competitor": "P3", "praise": "P3", "other": "P3", "spam": "hide",
}
_ACTION = {
    "complaint": "human_reply_now", "order": "move_to_inbox_collect_details",
    "return_exchange": "human_reply_now", "price": "reply_price_publicly",
    "delivery": "reply_delivery_info", "payment": "reply_payment_info",
    "size_stock": "reply_stock_info", "competitor": "reply_value_not_price_war",
    "praise": "thank_and_invite", "other": "review_manually", "spam": "hide_and_report",
}
_BANGLISH = re.compile(r"\b(koto|dam|daam|nibo|chai|lagbe|ache|ase|hobe|kobe|vai|apu|dhonnobad|kharap|bhalo|valo|shundor|sundor|ferot|bodli|kotodin|pabo)\b", re.I)
_BANGLA = re.compile(r"[\u0980-\u09FF]")


def detect_language(text: str) -> str:
    if _BANGLA.search(text):
        return "bn"
    if _BANGLISH.search(text):
        return "banglish"
    return "en"


@dataclass
class Triage:
    text: str
    intent: str
    language: str
    priority: str
    action: str
    signals: list[str] = field(default_factory=list)
    secondary_intents: list[str] = field(default_factory=list)
    reply_draft: str = ""
    needs_human: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


def _draft(intent: str, language: str, product: Mapping[str, object]) -> str:
    """Reply draft. Only facts present in ``product`` are stated; missing
    facts stay as explicit [placeholders] for the seller to fill."""
    price = product.get("price_bdt")
    charge = product.get("delivery_charge_bdt")
    name = str(product.get("name", "")).strip()
    p = f"৳{price}" if price not in (None, "") else "[price]"
    c = f"৳{charge}" if charge not in (None, "") else "[delivery charge]"
    label = f" ({name})" if name else ""
    drafts = {
        "price": {
            "bn": f"ধন্যবাদ! দাম {p}{label}। অর্ডার করতে ইনবক্সে নাম, ঠিকানা ও মোবাইল নম্বর পাঠান।",
            "banglish": f"Dhonnobad! Dam {p}{label}. Order korte inbox e naam, thikana o mobile number pathan.",
            "en": f"Thanks! The price is {p}{label}. To order, please inbox your name, address and mobile number.",
        },
        "order": {
            "bn": "ধন্যবাদ! অর্ডার নিশ্চিত করতে ইনবক্সে নাম, সম্পূর্ণ ঠিকানা ও মোবাইল নম্বর পাঠান।",
            "banglish": "Dhonnobad! Order confirm korte inbox e naam, full thikana o mobile number pathan.",
            "en": "Thanks! To confirm your order, please inbox your name, full address and mobile number.",
        },
        "delivery": {
            "bn": f"ডেলিভারি চার্জ {c}। আপনার এলাকা জানালে সময় জানিয়ে দিচ্ছি।",
            "banglish": f"Delivery charge {c}. Apnar elaka janale somoy janiye dicchi.",
            "en": f"Delivery charge is {c}. Tell us your area and we will confirm the timeline.",
        },
        "payment": {
            "bn": "ক্যাশ অন ডেলিভারি আছে কিনা ও অগ্রিমের নিয়ম ইনবক্সে জানিয়ে দিচ্ছি — অনুগ্রহ করে মেসেজ করুন।",
            "banglish": "COD ache kina o advance er niyom inbox e janiye dicchi — please message korun.",
            "en": "Please inbox us and we will confirm cash-on-delivery and any advance rule for your area.",
        },
        "size_stock": {
            "bn": "কোন সাইজ/কালার লাগবে জানান, স্টক দেখে এখনই জানাচ্ছি।",
            "banglish": "Kon size/colour lagbe janan, stock dekhe ekhoni janacchi.",
            "en": "Tell us the size/colour you need and we will check stock right away.",
        },
        "complaint": {
            "bn": "দুঃখিত এই অভিজ্ঞতার জন্য। অনুগ্রহ করে ইনবক্সে অর্ডার নম্বরটি পাঠান, আমরা এখনই দেখছি।",
            "banglish": "Dukkhito ei oviggotar jonno. Please inbox e order number ta pathan, amra ekhoni dekhchi.",
            "en": "Sorry about this experience. Please inbox your order number and we will look into it right away.",
        },
        "return_exchange": {
            "bn": "অবশ্যই, ইনবক্সে অর্ডার নম্বর ও কারণটি পাঠান — নিয়ম অনুযায়ী ব্যবস্থা করছি।",
            "banglish": "Obosshoi, inbox e order number o karon ta pathan — niyom onujayi bebostha korchi.",
            "en": "Of course — please inbox your order number and the reason, and we will arrange it per policy.",
        },
        "competitor": {
            "bn": "ধন্যবাদ জানানোর জন্য! আমাদের দামে মান ও সার্ভিস দুটোই থাকে — বিস্তারিত ইনবক্সে দিচ্ছি।",
            "banglish": "Dhonnobad jananor jonno! Amader dame man o service dutoi thake — details inbox e dicchi.",
            "en": "Thanks for telling us! Our price covers quality and service — details in your inbox.",
        },
        "praise": {
            "bn": "অনেক ধন্যবাদ! ❤️", "banglish": "Onek dhonnobad! ❤️", "en": "Thank you so much! ❤️",
        },
        "spam": {"bn": "", "banglish": "", "en": ""},
        "other": {
            "bn": "ধন্যবাদ! বিস্তারিত জানতে ইনবক্স করুন।",
            "banglish": "Dhonnobad! Details jante inbox korun.",
            "en": "Thanks! Please inbox us for details.",
        },
    }
    return drafts[intent][language]


def triage_comment(text: str, product: Optional[Mapping[str, object]] = None) -> Triage:
    clean = (text or "").strip()
    if not clean:
        raise ValueError("comment text is empty")
    product = product or {}
    matched: list[tuple[str, str]] = []
    for intent, patterns in _RULES:
        for pat in patterns:
            m = re.search(pat, clean, re.I)
            if m:
                matched.append((intent, m.group(0)))
                break
    intent = matched[0][0] if matched else "other"
    language = detect_language(clean)
    return Triage(
        text=clean, intent=intent, language=language,
        priority=_PRIORITY[intent], action=_ACTION[intent],
        signals=[f"{i}:{s}" for i, s in matched],
        secondary_intents=[i for i, _ in matched[1:]],
        reply_draft=_draft(intent, language, product),
        needs_human=intent in {"complaint", "return_exchange", "spam"},
    )


def triage_batch(rows: Iterable[Mapping[str, str]],
                 product: Optional[Mapping[str, object]] = None,
                 now: Optional[datetime] = None,
                 sla_hours: float = 4.0) -> list[dict]:
    """Triage CSV-like rows (comment/text, optional author, created_at).

    Adds duplicate-author flagging and SLA age for unanswered comments.
    Output is sorted P1 first, then oldest first — the work queue.
    """
    now = now or datetime.now(timezone.utc)
    seen: dict[str, int] = {}
    out: list[dict] = []
    for row in rows:
        text = (row.get("comment") or row.get("text") or "").strip()
        if not text:
            continue
        author = (row.get("author") or "").strip()
        seen[author] = seen.get(author, 0) + 1 if author else 0
        item = triage_comment(text, product).to_dict()
        item["author"] = author
        item["author_comment_count"] = seen.get(author, 0)
        item["repeat_commenter"] = bool(author) and seen[author] > 1
        age = None
        raw_ts = (row.get("created_at") or "").strip()
        if raw_ts:
            try:
                ts = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                age = round((now - ts).total_seconds() / 3600, 2)
            except ValueError:
                age = None
        item["age_hours"] = age
        item["sla_breached"] = bool(age is not None and age > sla_hours
                                    and item["priority"] in {"P1", "P2"})
        out.append(item)
    rank = {"P1": 0, "P2": 1, "P3": 2, "hide": 3}
    out.sort(key=lambda r: (rank[r["priority"]],
                            -(r["age_hours"] or 0)))
    return out


def summarize(items: Iterable[Mapping[str, object]]) -> dict:
    items = list(items)
    by_intent: dict[str, int] = {}
    by_priority: dict[str, int] = {}
    for it in items:
        by_intent[str(it["intent"])] = by_intent.get(str(it["intent"]), 0) + 1
        by_priority[str(it["priority"])] = by_priority.get(str(it["priority"]), 0) + 1
    total = len(items)
    price_asks = by_intent.get("price", 0)
    return {
        "total": total, "by_intent": by_intent, "by_priority": by_priority,
        "needs_human": sum(1 for i in items if i.get("needs_human")),
        "sla_breached": sum(1 for i in items if i.get("sla_breached")),
        "price_ask_share": round(price_asks / total, 3) if total else 0.0,
        "hint": ("Price is the top question — put the price in the post itself."
                 if total and price_asks / total >= 0.3 else
                 "No single dominant question; keep replying P1 first."),
    }


def to_csv(items: Iterable[Mapping[str, object]]) -> str:
    buf = io.StringIO()
    fields = ["priority", "intent", "language", "author", "text", "action",
              "reply_draft", "age_hours", "sla_breached", "repeat_commenter",
              "needs_human", "signals"]
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for it in items:
        row = dict(it)
        row["signals"] = ";".join(row.get("signals") or [])
        writer.writerow(row)
    return buf.getvalue()
