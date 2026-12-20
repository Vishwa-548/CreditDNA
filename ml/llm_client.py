import requests
from typing import Dict, Any


OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:7b"


SYSTEM_PROMPT = """
You are the CreditDNA MSME credit-intelligence explanation engine.

Your ONLY job is to explain results already calculated by the CreditDNA
scoring system for a small/medium business (MSME).

Rules:
1. Never calculate or modify any numbers.
2. Never invent financial or operational information.
3. Never approve or reject a loan — the lender makes that decision.
4. Never override CreditDNA's assessment.
5. Use ONLY the values provided.
6. Explain WHY the supplied result occurred.
7. Do not merely repeat the numbers.
8. For stress tests, explain what changed for the business and why.
9. Write exactly ONE concise sentence.
10. Maximum 240 characters.
11. Use simple language suitable for a non-expert lender or business owner.
12. Do NOT mention being an AI, language model, or any brand name.
13. When describing score changes, use "points", not "%".
14. Start explanations with: 'This' or 'Based on' or 'CreditDNA found'
"""


_OLLAMA_DISABLED = False


def generate_explanation(
    context: Dict[str, Any],
    explanation_type: str
) -> str:
    global _OLLAMA_DISABLED

    if _OLLAMA_DISABLED:
        return _fallback_explanation(context, explanation_type)

    prompt = f"""
{SYSTEM_PROMPT}

Explanation type:
{explanation_type}

CreditDNA results:
{context}

Explain WHY the result occurred in ONE concise sentence.
Do not calculate anything.
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL_NAME,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,
                    "num_predict": 100
                }
            },
            timeout=2
        )

        response.raise_for_status()
        data = response.json()
        return data["response"].strip()

    except Exception:
        _OLLAMA_DISABLED = True
        return _fallback_explanation(context, explanation_type)

def _fallback_explanation(
    context: Dict[str, Any],
    explanation_type: str
) -> str:

    if explanation_type == "creditdna_score":
        score = context.get("creditdna_score")
        return (
            f"This MSME's CreditDNA score is {score}/100, calculated from its revenue "
            f"stability, cash-flow health, debt pressure, payment discipline, customer "
            f"stability, and operational stability."
        )

    if explanation_type == "creditdna_dimension":
        dimension = context.get("dimension")
        score = context.get("score")
        return (
            f"The {dimension} score is {score}/100 — "
            f"CreditDNA computed this from the business's reported financial and operational data."
        )

    if explanation_type == "stress_test":
        scenario = context.get("scenario", "stress scenario")
        baseline = context.get("baseline_score", "")
        stressed = context.get("scenario_score", "")
        delta = context.get("score_change", "")
        sign = "+" if str(delta).startswith("-") is False and delta else ""
        return (
            f"Under the '{scenario}' scenario, the CreditDNA score shifted from "
            f"{baseline} to {stressed} ({sign}{delta} points), "
            f"reflecting the change in revenue, cash flow, or debt pressure applied."
        )

    return "CreditDNA has computed this result from the business's submitted profile."