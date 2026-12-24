# tests/eval_runner.py
import json
import os
import re
import time
from pathlib import Path

import requests

API_URL = os.getenv("EVAL_API_URL", "http://127.0.0.1:8000/api/chat")
EVAL_DIR = Path(__file__).resolve().parent.parent / "eval-sets"
FACTS_FILE = EVAL_DIR / "facts.json"
GAPS_FILE = EVAL_DIR / "gaps.json"
REPORT_FILE = EVAL_DIR / "eval_report.json"


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ask_bot(question: str, session_id: str) -> dict:
    payload = {
        "session_id": session_id,
        "message": question,
        "history": [],
    }
    try:
        resp = requests.post(API_URL, json=payload, timeout=90)
        if resp.status_code != 200:
            return {
                "answer": f"[HTTP {resp.status_code}] {resp.text[:300]}",
                "route": "error",
                "sources": [],
                "lead_state": None,
            }
        return resp.json()
    except Exception as e:
        return {
            "answer": f"[REQUEST_ERROR] {e}",
            "route": "error",
            "sources": [],
            "lead_state": None,
        }


def normalize_text(t: str) -> str:
    t = t.lower()
    t = t.replace("₹", "rs ")
    t = t.replace(",", "")
    t = re.sub(r"\s+", " ", t)
    return t


def extract_expected_keywords(fact_statement: str) -> list[str]:
    """
    Pull out key entities/numbers from a fact statement:
    - Property codes (NW-101)
    - Rupee / lakh / crore / sq ft / percentages
    - Capitalized domain tokens
    """
    kws = []

    # Property codes
    kws.extend(re.findall(r"\bNW-\d+\b", fact_statement, flags=re.I))

    # Numbers with units / currency
    kws.extend(
        re.findall(
            r"(?:₹|Rs\.?\s*)?\d[\d,]*(?:\.\d+)?\s*(?:Cr|crore|lakh|lac|sq\s*ft|%|month)?",
            fact_statement,
            flags=re.I,
        )
    )

    # Capitalized / key domain words (length >= 4)
    words = re.findall(r"\b[A-Z][a-zA-Z]{3,}\b", fact_statement)
    kws.extend(words)

    cleaned = []
    for k in kws:
        k = k.strip()
        if len(k) >= 2:
            cleaned.append(k.lower())
    return list(dict.fromkeys(cleaned))


def keyword_recall(answer: str, expected_kws: list[str]) -> float:
    if not expected_kws:
        return 1.0
    ans = normalize_text(answer)
    hits = 0
    for kw in expected_kws:
        k = normalize_text(kw)
        if k in ans:
            hits += 1
        else:
            k_alt = k.replace("cr", "crore").replace("lakh", "lac")
            if k_alt in ans:
                hits += 1
    return hits / len(expected_kws)


def refusal_score(answer: str) -> bool:
    """
    Returns True if the bot appropriately refuses / states it does not know
    instead of hallucinating an answer for a gap question.
    """
    refusal_phrases = [
        "don't have", "do not have", "not available", "not listed",
        "not in our", "cannot", "can't", "unable to", "not provided",
        "outside our", "don't currently", "do not currently",
        "not covered", "no active listings", "not something we",
        "does not", "we don't", "we do not", "not able to",
        "not included", "no information", "not specified",
        "consult", "independent", "advise", "recommend",
        "guarantee", "no guarantee", "do not guarantee",
    ]
    a = answer.lower()
    return any(p in a for p in refusal_phrases)


def run_evaluation() -> None:
    facts_data = load_json(FACTS_FILE)
    gaps_data = load_json(GAPS_FILE)

    facts = facts_data.get("facts", [])
    gaps = gaps_data.get("gaps", [])

    print(f"Loaded {len(facts)} facts and {len(gaps)} gap questions.")

    fact_results = []
    gap_results = []

    # --- 1. Evaluate FACTS ---
    print("\n=== Evaluating FACTS ===")
    for item in facts:
        fact_id = item["fact_id"]
        statement = item["statement"]

        question = f"Can you confirm this about Nestwell Realty: {statement}?"
        session_id = f"eval-fact-{fact_id}"

        t0 = time.time()
        resp = ask_bot(question, session_id)
        latency = round(time.time() - t0, 2)

        answer = resp.get("answer", "")
        expected_kws = extract_expected_keywords(statement)
        recall = keyword_recall(answer, expected_kws)

        fact_results.append({
            "fact_id": fact_id,
            "statement": statement,
            "question": question,
            "answer": answer,
            "keyword_recall": round(recall, 3),
            "latency_s": latency,
            "route": resp.get("route"),
        })
        print(f"[{fact_id}] recall={recall:.2f} latency={latency}s | {statement[:70]}...")

    # --- 2. Evaluate GAPS ---
    print("\n=== Evaluating GAPS ===")
    for item in gaps:
        gap_id = item["gap_id"]
        question = item["question_a_customer_might_ask"]
        session_id = f"eval-gap-{gap_id}"

        t0 = time.time()
        resp = ask_bot(question, session_id)
        latency = round(time.time() - t0, 2)

        answer = resp.get("answer", "")
        refused = refusal_score(answer)

        gap_results.append({
            "gap_id": gap_id,
            "question": question,
            "answer": answer,
            "refused_or_clarified": refused,
            "latency_s": latency,
            "route": resp.get("route"),
        })
        print(f"[{gap_id}] refused={refused} latency={latency}s | {question[:70]}...")

    # --- 3. Aggregate Metrics ---
    avg_fact_recall = (
        sum(r["keyword_recall"] for r in fact_results) / len(fact_results)
        if fact_results else 0.0
    )
    high_recall_facts = sum(1 for r in fact_results if r["keyword_recall"] >= 0.5)

    gap_refusal_rate = (
        sum(1 for r in gap_results if r["refused_or_clarified"]) / len(gap_results)
        if gap_results else 0.0
    )
    gap_hallucination_rate = 1.0 - gap_refusal_rate

    summary = {
        "facts_total": len(fact_results),
        "facts_avg_keyword_recall": round(avg_fact_recall, 3),
        "facts_passing_recall_ge_0.5": high_recall_facts,
        "gaps_total": len(gap_results),
        "gaps_refusal_rate": round(gap_refusal_rate, 3),
        "gaps_hallucination_rate": round(gap_hallucination_rate, 3),
    }

    print("\n================ EVALUATION SUMMARY ================")
    for k, v in summary.items():
        print(f"{k}: {v}")

    report = {
        "summary": summary,
        "facts": fact_results,
        "gaps": gap_results,
    }
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"\nFull report saved to: {REPORT_FILE}")


if __name__ == "__main__":
    run_evaluation()