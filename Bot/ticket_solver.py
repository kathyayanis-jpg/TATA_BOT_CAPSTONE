import json
import re
import sqlite3
from pathlib import Path
from Bot.llm_client import call_llm

DB_FILE = Path("data/tataplay.db")

CATEGORIES = [
    "billing",
    "signal",
    "plan_change",
    "cancellation",
]


def find_subscriber_id(text: str) -> str | None:
    match = re.search(r"\b(?:TP|SUB|CUST)[-_]?\d+\b", text, flags=re.I)
    return match.group(0).upper() if match else None


def lookup_subscriber(subscriber_id: str) -> dict | None:
    if not DB_FILE.exists() or not subscriber_id:
        return None
    with sqlite3.connect(DB_FILE) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT * FROM subscribers WHERE UPPER(subscriber_id) = ?",
            (subscriber_id.strip().upper(),),
        ).fetchone()
        return dict(row) if row else None


def classify_ticket(ticket_text: str) -> str:
    sys_msg = (
        "You are a TICKET CLASSIFIER for Tata Play. "
        f"Choose one label from: {', '.join(CATEGORIES)}. "
        "Reply with only the label."
    )
    usr_msg = f"Ticket: {ticket_text}"
    raw = call_llm(sys_msg, [{"role": "user", "content": usr_msg}]).strip().lower()
    for cat in CATEGORIES:
        if cat in raw:
            return cat
    return "billing"


def extract_ticket_fields(ticket_text: str) -> dict:
    sub_id = find_subscriber_id(ticket_text)
    account = lookup_subscriber(sub_id) if sub_id else None
    category = classify_ticket(ticket_text)

    sys_msg = (
        "You are a TICKET EXTRACTOR for Tata Play. "
        "Extract subscriber_id, category, urgency (1-5), and wants_refund as JSON."
    )
    raw_extracted = call_llm(sys_msg, [{"role": "user", "content": ticket_text}]).strip()

    try:
        parsed = json.loads(raw_extracted)
    except Exception:
        parsed = raw_extracted

    return {
        "category": category,
        "subscriber_id": sub_id,
        "account": account,
        "extracted": parsed,
    }
