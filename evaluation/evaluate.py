import sys, os, json, time

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))
from rag import retrieve
from llm import ask_llm

# Ground truth test dataset — based on sample biology study guide
# Extend these with questions from YOUR uploaded PDFs for better coverage
TEST_CASES = [
    {
        "question": "What are the three tenets of cell theory?",
        "expected_keywords": ["organisms", "cells", "unit", "division", "pre-existing"],
    },
    {
        "question": "What do ribosomes do in biological cells?",
        "expected_keywords": ["protein", "synthesis", "amino", "mrna", "translation"],
    },
    {
        "question": "Why are mitochondria called the powerhouse of the cell?",
        "expected_keywords": ["atp", "energy", "respiration", "chemical"],
    },
    {
        "question": "What is the difference between diffusion and osmosis?",
        "expected_keywords": ["water", "membrane", "concentration", "permeable", "passive"],
    },
    {
        "question": "What is active transport and what does it require?",
        "expected_keywords": ["atp", "energy", "gradient", "pump", "against"],
    },
    {
        "question": "What do chloroplasts do?",
        "expected_keywords": ["photosynthesis", "sunlight", "glucose", "oxygen", "chlorophyll"],
    },
    {
        "question": "What is the role of chlorophyll in photosynthesis?",
        "expected_keywords": ["absorb", "sunlight", "light", "pigment"],
    },
    {
        "question": "How does the sodium-potassium pump work?",
        "expected_keywords": ["active", "transport", "atp", "energy", "gradient"],
    },
]


def keyword_score(answer: str, expected_keywords: list) -> float:
    """Calculate what fraction of expected keywords appear in the answer."""
    answer_lower = answer.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in answer_lower)
    return hits / len(expected_keywords) if expected_keywords else 0


def run_evaluation():
    print("=" * 60)
    print("AI Study Assistant - Evaluation Harness")
    print("=" * 60)

    results = []
    for i, case in enumerate(TEST_CASES, 1):
        q = case["question"]
        print(f"\n[{i}/{len(TEST_CASES)}] {q}")

        start = time.time()
        chunks = retrieve(q)
        retrieval_hit = len(chunks) > 0

        if chunks:
            answer = ask_llm(q, chunks)
        else:
            answer = "No context retrieved"

        latency = round(time.time() - start, 2)
        score = keyword_score(answer, case["expected_keywords"])
        matched = [kw for kw in case["expected_keywords"] if kw.lower() in answer.lower()]

        print(f"  Retrieval: {'HIT' if retrieval_hit else 'MISS'} ({len(chunks)} chunks)")
        print(f"  Keywords:  {len(matched)}/{len(case['expected_keywords'])} -> {score:.0%}")
        print(f"  Latency:   {latency}s")
        print(f"  Answer:    {answer[:120]}...")

        results.append({
            "question": q,
            "answer": answer[:200] + "..." if len(answer) > 200 else answer,
            "retrieval_hit": retrieval_hit,
            "keyword_score": round(score, 2),
            "matched_keywords": matched,
            "latency_seconds": latency,
        })

    # Summary
    avg_score = sum(r["keyword_score"] for r in results) / len(results)
    avg_latency = sum(r["latency_seconds"] for r in results) / len(results)
    retrieval_rate = sum(r["retrieval_hit"] for r in results) / len(results)

    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY")
    print("=" * 60)
    print(f"Total queries:              {len(results)}")
    print(f"Retrieval hit rate:         {retrieval_rate:.0%}")
    print(f"Avg keyword relevance:      {avg_score:.0%}")
    print(f"Avg latency:               {avg_latency:.2f}s")
    print("=" * 60)

    # Save results
    output_path = os.path.join(os.path.dirname(__file__), "evaluation_results.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_queries": len(results),
            "retrieval_hit_rate": round(retrieval_rate, 2),
            "avg_keyword_relevance": round(avg_score, 2),
            "avg_latency_seconds": round(avg_latency, 2),
            "results": results,
        }, f, indent=2)
    print(f"\nDetailed results saved to: {output_path}")


if __name__ == "__main__":
    run_evaluation()
