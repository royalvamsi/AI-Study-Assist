import os
import sys
import json
import time

# Add backend directory to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))

from rag import retrieve, get_stats
from llm import ask_llm

# Ground truth test dataset
TEST_SUITE = [
    {
        "query": "What do ribosomes do in biological cells?",
        "expected_keywords": ["protein synthesis", "amino acids", "mrna", "translation"],
        "topic": "Cell Organelles"
    },
    {
        "query": "Why are mitochondria referred to as the powerhouse of the cell?",
        "expected_keywords": ["atp", "energy", "cellular respiration"],
        "topic": "Cellular Respiration"
    },
    {
        "query": "What is the difference between diffusion and osmosis?",
        "expected_keywords": ["water", "membrane", "concentration", "permeable"],
        "topic": "Cellular Transport"
    },
    {
        "query": "What is active transport and what does it require?",
        "expected_keywords": ["atp", "gradient", "energy"],
        "topic": "Membrane Transport"
    }
]

def run_evaluation():
    print("=" * 60)
    print("AI Study Assistant - Automated RAG Evaluation Harness")
    print("=" * 60)

    stats = get_stats()
    print(f"Current ChromaDB Indexed Chunks: {stats.get('total_chunks', 0)}")
    
    if stats.get("total_chunks", 0) == 0:
        print("\n[WARNING] ChromaDB collection has 0 chunks.")
        print("Please ingest a study document first (via the UI or by running evaluation/create_sample_data.py).")
        return

    results = []
    retrieval_hits = 0
    keyword_matches = 0

    for i, test in enumerate(TEST_SUITE, 1):
        q = test["query"]
        expected = test["expected_keywords"]
        print(f"\n[{i}/{len(TEST_SUITE)}] Query: {q}")

        start_t = time.time()
        chunks = retrieve(q, top_k=3)
        retrieval_time = (time.time() - start_t) * 1000

        retrieved_text = " ".join(chunks).lower()
        chunk_hit = any(k.lower() in retrieved_text for k in expected)
        if chunk_hit:
            retrieval_hits += 1

        print(f"  -> Retrieved {len(chunks)} chunks in {retrieval_time:.1f}ms (Relevance hit: {chunk_hit})")

        # Query LLM (Groq)
        answer = ask_llm(q, chunks)
        answer_lower = answer.lower()
        matched = [k for k in expected if k.lower() in answer_lower]
        has_hit = len(matched) > 0

        if has_hit:
            keyword_matches += 1

        print(f"  -> Answer: {answer[:140]}...")
        print(f"  -> Matched expected keywords: {matched} ({'PASS' if has_hit else 'FAIL'})")

        results.append({
            "query": q,
            "topic": test["topic"],
            "retrieval_hit": chunk_hit,
            "keyword_match": has_hit,
            "matched_keywords": matched,
            "answer_preview": answer[:200]
        })

    retrieval_rate = (retrieval_hits / len(TEST_SUITE)) * 100
    answer_accuracy = (keyword_matches / len(TEST_SUITE)) * 100

    print("\n" + "=" * 60)
    print("EVALUATION SUMMARY REPORT")
    print("=" * 60)
    print(f"Total Test Queries      : {len(TEST_SUITE)}")
    print(f"Retrieval Recall Hit Rate: {retrieval_rate:.1f}%")
    print(f"Grounded Answer Accuracy : {answer_accuracy:.1f}%")
    print("=" * 60)

    # Save evaluation output
    output_path = os.path.join(os.path.dirname(__file__), "evaluation_report.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "total_queries": len(TEST_SUITE),
            "retrieval_recall_hit_rate": retrieval_rate,
            "grounded_answer_accuracy": answer_accuracy,
            "details": results
        }, f, indent=2)
    print(f"Detailed JSON report saved to: {output_path}")

if __name__ == "__main__":
    run_evaluation()
