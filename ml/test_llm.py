"""Manual smoke script for the LLM explanation wrapper (Ollama or fallback)."""
try:
    from .llm_client import generate_explanation
except ImportError:
    from llm_client import generate_explanation

context = {
    "scenario": "Revenue Decreases 20%",
    "baseline_score": 78.4,
    "scenario_score": 61.2,
    "score_change": -17.2,
}

explanation = generate_explanation(context, "stress_test")

print("\nCreditDNA explanation:\n")
print(explanation)
