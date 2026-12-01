import re
from pathlib import Path
from Bot.llm_client import call_llm

POLICY_FOLDER = Path("data/policies")

REPLACEMENTS = [
    (r"top-?up|topped up|top up", "recharge"),
    (r"\bmoney\b", "amount"),
    (r"\bdeducted\b", "debited"),
    (r"\bback to back\b", "another"),
    (r"\bget it back\b", "returned"),
    (r"\bcheaper\b", "downgrade"),
    (r"\bextra channel packs\b", "add-on packs"),
    (r"\bat once\b", "at a time"),
    (r"\bkeep\b", "hold"),
    (r"\bcustomers?\b", "subscriber"),
    (r"long-term", "tenure"),
    (r"likely to leave", "High risk"),
    (r"breaking up|freezing", "pixelation"),
    (r"\bpicture\b", "signal"),
]


def load_all_policies() -> dict[str, str]:
    docs = {}
    for file_path in sorted(POLICY_FOLDER.glob("*.txt")):
        docs[file_path.name] = file_path.read_text(encoding="utf-8").strip()
    return docs


def clean_words(text: str) -> set[str]:
    for pat, rep in REPLACEMENTS:
        text = re.sub(pat, rep, text, flags=re.I)
    return {w[:5] for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 2}


def check_best_policy(question: str, docs: dict[str, str]) -> tuple[str, str]:
    q_stems = clean_words(question)
    best_file, best_score = "", 0
    for filename, content in docs.items():
        score = len(q_stems & clean_words(content))
        if score > best_score:
            best_file, best_score = filename, score
    if not best_file:
        best_file = next(iter(docs))
    return best_file, docs[best_file]

def answer_policy_question(question: str) -> tuple[str, str]:
    docs = load_all_policies()
    matched_file, policy_text = check_best_policy(question, docs)

    system_prompt = (
        "You are a POLICY ASSISTANT for Tata Play. "
        "Answer using only the provided context. If the answer is not in the context, say you do not have enough information."
    )
    user_prompt = f"CONTEXT:\n[{matched_file}] {policy_text}\n\nQUESTION: {question}"
    reply = call_llm(system_prompt, [{"role": "user", "content": user_prompt}])
    return matched_file, reply