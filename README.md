<p align="center"><img src="assets/banner.svg" alt="Bangla Comment Triage banner" width="100%"></p>

<h1 align="center">Bangla Comment Triage</h1>
<p align="center"><b>Turn a flooded Facebook comment section — “dam koto?”, “1 ta nibo”, “refund chai” — into a prioritized, ready-to-reply queue.</b></p>

<p align="center">
<img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-c9a227">
<img alt="CI" src="https://img.shields.io/badge/CI-GitHub%20Actions-0a1628">
<img alt="Version 0.1.0" src="https://img.shields.io/badge/Version-0.1.0-c9a227">
<img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-0a1628">
<img alt="PRs Welcome" src="https://img.shields.io/badge/PRs-Welcome-c9a227">
</p>

## Why this exists

Bangladeshi F-commerce sellers wake up to forty “price?” comments, a few real orders buried between them, and a complaint nobody saw. Paid inbox suites exist, but there was no small, offline, explainable tool that understands Bangla script, Banglish and English together, ranks what to answer first, and drafts the reply in the commenter's own language — without inventing a price and without auto-sending anything. This is that tool. It complements order parsing and inbox automation: it decides **what to answer first and what to say**.

## Key features

- **11 intents** — order, complaint, return/exchange, price, delivery, payment, size/stock, spam, competitor, praise, other — with the matched signals shown for every decision.
- **Language-aware** — detects Bangla script, Banglish and English; reply drafts mirror the commenter's language.
- **Priority queue** — P1 (orders, complaints, returns) → P2 (price/delivery/payment/stock) → P3 → hide (spam), oldest first inside a priority.
- **Honest drafts** — prices and delivery charges appear only when you supply them in a product JSON; otherwise the draft keeps an explicit `[price]` placeholder. Nothing is ever auto-sent.
- **Batch CSV mode** — repeat-commenter flagging, unanswered-age and SLA-breach flags, intent summary with a “put the price in the post” hint when price asks dominate.
- **Zero dependencies** — Python 3.10+ standard library only; runs offline anywhere.

## Architecture

<p align="center"><img src="assets/architecture.svg" alt="Architecture: comments to intent and language detection, priority queue, human replies" width="100%"></p>

Comments (single text or CSV) → rule-based intent + language detection with explainable signals → priority/SLA queue with reply drafts → a human reviews and replies. Complaints, returns and spam are always flagged `needs_human`.

## Quick start

```bash
git clone https://github.com/abusamet/bangla-comment-triage.git
cd bangla-comment-triage
PYTHONPATH=src python3 -m bangla_comment_triage triage "dam koto vai?" --product examples/product.json
PYTHONPATH=src python3 -m bangla_comment_triage batch examples/comments.csv --product examples/product.json --json
```

Example output (verified against this code):

```json
{
  "text": "dam koto vai?",
  "intent": "price",
  "language": "banglish",
  "priority": "P2",
  "action": "reply_price_publicly",
  "signals": ["price:dam"],
  "reply_draft": "Dhonnobad! Dam ৳1250 (Example Cotton Panjabi). Order korte inbox e naam, thikana o mobile number pathan.",
  "needs_human": false
}
```

The example product and comments in `examples/` are fictional sample data. Your product JSON is `{"name": ..., "price_bdt": ..., "delivery_charge_bdt": ...}` — omit a field and the draft shows a placeholder instead of guessing.

Run the tests:

```bash
python3 -m pip install pytest
PYTHONPATH=src python3 -m pytest -q
```

## Agentic prompts & automation

- [`prompts/system_agent.md`](prompts/system_agent.md) — system prompt for an AI moderator that uses this triage output and never auto-sends.
- [`prompts/automation_workflow.md`](prompts/automation_workflow.md) — hourly comment-sweep workflow (export → triage → human reply → log), with approval gates.

## Limitations

Rule-based classification is explainable but not magic: sarcasm, heavy misspellings and mixed-intent comments can land in `other` for manual review — that is deliberate. It does not connect to Facebook/Meta APIs, scrape anything, or send replies; you export or paste comments and stay in control.

## Roadmap

- More Banglish spelling variants from real (anonymized) comment corpora.
- Optional MCP wrapper so agents can call triage as a tool.
- Per-page custom keyword rules via JSON config.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New Bangla/Banglish phrases with a failing test first are especially welcome.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Abu Samet Ibna Haque.
