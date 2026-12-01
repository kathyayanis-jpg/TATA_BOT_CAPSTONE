import json
import os
from typing import Literal

import pandas as pd
from pydantic import BaseModel, Field, field_validator

import mock_llm

RISK_CSV_PATH = os.path.join("data", "processed", "revenue_at_risk.csv")
OUT_BRIEFS_PATH = os.path.join("data", "processed", "retention_briefs.json")
CHURN_THRESHOLD = 0.20
FN_COST_INR = 1200
FP_COST_INR = 300
TOP_SUBSCRIBERS_COUNT = 5  # Focus outreach on highest revenue-at-risk subscribers


class RetentionBrief(BaseModel):
    """Pydantic v2 schema that checks every retention brief before saving."""

    subscriber_id: str = Field(..., min_length=2)
    segment: int = Field(..., ge=0, le=3)
    risk_tier: Literal["HIGH", "MEDIUM", "LOW"]
    p_churn: float = Field(..., ge=0.0, le=1.0)
    expected_revenue_at_risk_inr: float = Field(..., ge=0.0)
    matched_policies: list[str] = Field(..., min_length=1)
    recommended_action: str = Field(..., min_length=10)
    agent_talking_points: list[str] = Field(..., min_length=1)
    escalation_required: bool = False

    @field_validator("recommended_action")
    @classmethod
    def clean_action(cls, value: str) -> str:
        """Remove extra spaces so text stays neat and compact."""
        cleaned = " ".join(value.split()).strip()
        if not cleaned:
            raise ValueError("recommended_action cannot be empty")
        return cleaned


def load_policy_corpus() -> list[dict[str, str]]:
    """Load core retention rules once without scanning big folders unnecessarily."""
    return [
        {
            "id": "POL-01-HIGH-CHURN-OUTREACH",
            "topic": "high churn closure support_calls",
            "rule": (
                f"Subscribers with churn risk >= {CHURN_THRESHOLD:.2f} or an open closure request "
                "get priority help to fix issues before disconnection."
            ),
        },
        {
            "id": "POL-02-REPEAT-SUPPORT-CARE",
            "topic": "support_calls_90d failed recharge billing",
            "rule": (
                "Subscribers with 4+ support calls in 90 days or failed pre-cutoff recharges "
                "get billing clarity and help setting up UPI or Auto-Renew."
            ),
        },
        {
            "id": "POL-03-HIGH-VALUE-ADDON-FIT",
            "topic": "plan_id add_on_count hd sports revenue",
            "rule": (
                "Match plan or add-ons to actual weekly watch hours instead of offering "
                "unneeded blanket discounts."
            ),
        },
        {
            "id": "POL-04-COST-GUARDRAIL",
            "topic": "cost threshold fn fp retention",
            "rule": (
                f"Missed churn costs INR {FN_COST_INR:,} vs. INR {FP_COST_INR:,} false alarm; "
                "keep outreach focused on top revenue at risk to save effort and cost."
            ),
        },
    ]


def retrieve_policies(row: pd.Series, corpus: list[dict[str, str]], top_k: int = 2) -> list[str]:
    """Pick the top matching policies for one subscriber in a lightweight way."""
    keywords = set()
    p_churn = float(row.get("p_churn", 0.0))
    support_calls = float(row.get("support_calls_90d", 0.0))
    failed_rech = float(row.get("pre_cutoff_failed_count", 0.0))
    closure_req = str(row.get("closure_request_logged", "No")).strip().lower()
    exp_rev = float(row.get("expected_revenue_at_risk_inr", 0.0))

    if p_churn >= CHURN_THRESHOLD or closure_req == "yes":
        keywords.update(["high", "churn", "closure", "retention"])
    if support_calls >= 4 or failed_rech >= 2:
        keywords.update(["support_calls_90d", "failed", "recharge", "billing"])
    if exp_rev >= 500 or float(row.get("add_on_count", 0.0)) >= 1:
        keywords.update(["plan_id", "add_on_count", "revenue"])
    keywords.update(["cost", "retention"])

    ranked_rules = []
    for policy in corpus:
        text = f"{policy['topic']} {policy['rule']}".lower()
        score = sum(1 for word in keywords if word in text)
        ranked_rules.append((score, policy))

    ranked_rules.sort(key=lambda pair: pair[0], reverse=True)
    chosen = [f"{item['id']}: {item['rule']}" for score, item in ranked_rules[:top_k] if score > 0]
    return chosen or [f"{corpus[0]['id']}: {corpus[0]['rule']}"]


def call_mock_llm_eco(prompt: str) -> str:
    """Call mock_llm.py if a matching helper exists; otherwise use a lean local note."""
    for func_name in ["generate_response", "generate", "complete", "call_llm", "ask", "chat"]:
        fn = getattr(mock_llm, func_name, None)
        if callable(fn):
            try:
                result = fn(prompt)
                return result if isinstance(result, str) else json.dumps(result)
            except Exception as exc:
                return f"Fallback note: {exc}"

    return "Targeted outreach recommended based on churn risk, recent support calls, and watch hours."


def build_brief(row: pd.Series, corpus: list[dict[str, str]]) -> RetentionBrief:
    """Build and validate one subscriber retention brief using Pydantic v2."""
    p_churn = float(row["p_churn"])
    exp_rev = float(row["expected_revenue_at_risk_inr"])
    pred_spend = float(row["pred_next_spend_inr"])
    watch_hrs = float(row["hours_watched_per_week"])
    support_calls = int(row["support_calls_90d"])
    closure_flag = str(row["closure_request_logged"]).strip()

    if p_churn >= 0.70 or exp_rev >= 800.0:
        risk_tier: Literal["HIGH", "MEDIUM", "LOW"] = "HIGH"
    elif p_churn >= CHURN_THRESHOLD:
        risk_tier = "MEDIUM"
    else:
        risk_tier = "LOW"

    matched = retrieve_policies(row, corpus, top_k=2)
    prompt = (
        f"ID={row['subscriber_id']}, seg={int(row['segment'])}, plan={row['plan_id']}, "
        f"p_churn={p_churn:.2f}, risk_inr={exp_rev:.2f}, calls={support_calls}, closure={closure_flag}"
    )
    llm_note = " ".join(call_mock_llm_eco(prompt).split()).strip()[:160]

    action = (
        f"Reach out to {row['subscriber_id']} (INR {exp_rev:.2f} at risk): address support/closure "
        f"needs and review plan {row['plan_id']} vs {watch_hrs:.1f} weekly watch hrs. Note: {llm_note}"
    )

    talking_points = [
        f"Churn risk is {p_churn:.1%} (alert threshold {CHURN_THRESHOLD:.0%}); predicted next spend is INR {pred_spend:.2f}.",
        f"90-day support calls: {support_calls}; closure request logged: {closure_flag}.",
        f"Primary policy: {matched[0]}",
    ]

    payload = {
        "subscriber_id": str(row["subscriber_id"]),
        "segment": int(row["segment"]),
        "risk_tier": risk_tier,
        "p_churn": round(p_churn, 4),
        "expected_revenue_at_risk_inr": round(exp_rev, 2),
        "matched_policies": matched,
        "recommended_action": action,
        "agent_talking_points": talking_points,
        "escalation_required": bool(risk_tier == "HIGH" or closure_flag.lower() == "yes"),
    }
    return RetentionBrief.model_validate(payload)


def main() -> None:
    """Run Part D once on the top revenue-at-risk subscribers and save JSON."""
    if not os.path.exists(RISK_CSV_PATH):
        raise FileNotFoundError(f"Missing {RISK_CSV_PATH}. Run `python revenuerisk_.py` first.")

    df = pd.read_csv(RISK_CSV_PATH)
    top_df = df.head(TOP_SUBSCRIBERS_COUNT)
    corpus = load_policy_corpus()

    briefs = [build_brief(row, corpus).model_dump() for _, row in top_df.iterrows()]

    os.makedirs(os.path.dirname(OUT_BRIEFS_PATH), exist_ok=True)
    with open(OUT_BRIEFS_PATH, "w", encoding="utf-8") as f:
        json.dump(briefs, f, indent=2)

    print(f"Saved {len(briefs)} eco-friendly, Pydantic-validated briefs to {OUT_BRIEFS_PATH}\n")
    for item in briefs:
        print(
            f"[{item['risk_tier']}] {item['subscriber_id']} (Seg {item['segment']}) | "
            f"p_churn={item['p_churn']:.2f} | Risk=INR {item['expected_revenue_at_risk_inr']:.2f} | "
            f"Escalate={item['escalation_required']}"
        )
        print(f"  Action: {item['recommended_action']}\n")


if __name__ == "__main__":
    main()