# Automation Workflow — Hourly Comment Sweep

Goal: no buyer comment waits unanswered, and no reply goes out unreviewed.

1. Export/paste new comments into a CSV (`comment,author,created_at`).
2. Run: `bangla-comment-triage batch comments.csv --product product.json --json`
3. Human reviews the queue P1 first; fill any [placeholders] from the real
   price list before sending. Complaints/returns are answered personally.
4. Hide spam; thank praise; move orders to inbox and collect details.
5. Log the summary. If `price_ask_share` stays high, put the price and
   delivery charge in the post itself — that is the real fix.
6. Approval gate: automation may prepare drafts on a schedule, but sending
   always needs a human tap.
