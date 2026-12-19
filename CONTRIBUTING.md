# Contributing

Thanks for helping Bangladeshi sellers answer comments faster.

1. Fork, branch, and add a failing test in `tests/` first — especially for new Bangla/Banglish phrases.
2. Keep the zero-dependency, offline, explainable design. Every new rule must surface in `signals`.
3. Never add auto-sending, scraping, or invented prices/charges in drafts.
4. Run `PYTHONPATH=src python3 -m pytest -q` and keep it green.
5. Open a pull request describing the phrase/intent you added and why.
