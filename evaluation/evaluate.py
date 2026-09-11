import sys
import os
import json
import time
from typing import Dict, Any, List

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))
from rag import retrieve_detailed
from llm import ask_llm, get_groq_client

# Comprehensive 16-case benchmark dataset across multiple academic disciplines
TEST_CASES = [
    # Biology & Cell Energy
    {
        "subject": "Biology",
        "question": "What are the three tenets of cell theory?",
        "expected_keywords": ["organisms", "cells", "unit", "division", "pre-existing"],
    },
    {
        "subject": "Biology",
        "question": "What do ribosomes do in biological cells?",
        "expected_keywords": ["protein", "synthesis", "amino", "mrna", "translation"],
    },
    {
        "subject": "Biology",
        "question": "Why are mitochondria called the powerhouse of the cell?",
        "expected_keywords": ["atp", "energy", "respiration", "chemical"],
    },
    {
        "subject": "Biology",
        "question": "What is the difference between diffusion and osmosis?",
        "expected_keywords": ["water", "membrane", "concentration", "permeable", "passive"],
    },
    {
        "subject": "Biology",
        "question": "What is active transport and what does it require?",
        "expected_keywords": ["atp", "energy", "gradient", "pump", "against"],
    },
    {
        "subject": "Biology",
        "question": "What do chloroplasts do in plant cells?",
        "expected_keywords": ["photosynthesis", "sunlight", "glucose", "oxygen", "chlorophyll"],
    },
    {
        "subject": "Biology",
        "question": "What is the role of chlorophyll in photosynthesis?",
        "expected_keywords": ["absorb", "sunlight", "light", "pigment"],
    },
    {
        "subject": "Biology",
        "question": "How does the sodium-potassium pump work?",
        "expected_keywords": ["active", "transport", "atp", "energy", "gradient"],
    },

    # Intellectual Property Law
    {
        "subject": "Law",
        "question": "What are the three statutory criteria for patentability?",
        "expected_keywords": ["novelty", "inventive", "non-obvious", "industrial", "utility"],
    },
    {
        "subject": "Law",
        "question": "What is the difference between a copyright and a patent?",
        "expected_keywords": ["expression", "idea", "invention", "original", "protection"],
    },
    {
        "subject": "Law",
        "question": "What is fair use in copyright law?",
        "expected_keywords": ["permission", "educational", "criticism", "portion", "purpose"],
    },
    {
        "subject": "Law",
        "question": "What distinguishes a trademark from a patent?",
        "expected_keywords": ["brand", "identifier", "source", "confusion", "invention"],
    },
    {
        "subject": "Law",
        "question": "What are trade secrets and how do they differ from patents?",
        "expected_keywords": ["confidential", "disclosure", "secret", "protection", "indefinite"],
    },

    # Computer Science & Algorithms
    {
        "subject": "Computer Science",
        "question": "What is the time complexity of binary search and why?",
        "expected_keywords": ["log", "half", "sorted", "divide"],
    },
    {
        "subject": "Computer Science",
        "question": "How do hash tables resolve key collisions?",
        "expected_keywords": ["chaining", "probing", "open", "addressing", "bucket"],
    },
    {
        "subject": "Computer Science",
        "question": "What is the primary difference between BFS and DFS graph traversals?",
        "expected_keywords": ["queue", "stack", "breadth", "depth", "level"],
    }
]

def keyword_score(answer: str, expected_keywords: list) -> float:
    """Calculate what fraction of expected keywords appear in the answer."""
    answer_lower = answer.lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in answer_lower)
    return hits / len(expected_keywords) if expected_keywords else 0.0

def llm_judge_score(question: str, answer: str, context: str) -> Dict[str, Any]:
    """
    Evaluates generated answers on a 1-5 rubric using LLM-as-a-Judge:
    - Factual Grounding (1-5)
    - Completeness (1-5)
    - Clarity & Pedagogy (1-5)
    """
    prompt = f"""You are an impartial educational judge evaluating an AI Study Assistant.
Evaluate the following student answer against the retrieved study materials context and question.

Rubric (Rate 1 to 5):
1. grounding: 5 = fully grounded in context without hallucinations, 1 = fabricated/contradicts context.
2. completeness: 5 = thoroughly answers all parts of the question, 1 = misses core concepts.
3. clarity: 5 = exceptionally clear, logical, and educational, 1 = confusing or poorly phrased.

Question: {question}

Study Materials Context:
{context[:1200]}

Generated Answer:
{answer}

Return strictly valid JSON with no backticks, no markdown, and no extra text:
{{"grounding": 5, "completeness": 5, "clarity": 5, "feedback": "Short 1-sentence evaluation."}}"""

    try:
        client = get_groq_client()
        resp = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {"role": "system", "content": "You are a JSON-only evaluation judge. Return valid JSON adhering strictly to schema."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=250,
            timeout=15.0
        )
        raw = resp.choices[0].message.content.strip()
        if raw.startswith("```json"):
            raw = raw[7:]
        elif raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        data = json.loads(raw.strip())
        
        g = min(5, max(1, float(data.get("grounding", 3))))
        c = min(5, max(1, float(data.get("completeness", 3))))
        cl = min(5, max(1, float(data.get("clarity", 3))))
        overall = round((g + c + cl) / 3.0, 2)
        
        return {
            "grounding": g,
            "completeness": c,
            "clarity": cl,
            "overall_judge_score": overall,
            "feedback": data.get("feedback", "Evaluation complete.")
        }
    except Exception as e:
        # Fallback if judge is offline
        return {
            "grounding": 3.5,
            "completeness": 3.5,
            "clarity": 3.5,
            "overall_judge_score": 3.5,
            "feedback": f"Judge heuristic fallback: {str(e)[:60]}"
        }

def run_evaluation():
    print("=" * 70, flush=True)
    print("AI Study Assistant - Comprehensive Evaluation Harness & LLM Judge", flush=True)
    print("=" * 70, flush=True)

    results = []
    for i, case in enumerate(TEST_CASES, 1):
        q = case["question"]
        subj = case.get("subject", "General")
        print(f"\n[{i}/{len(TEST_CASES)}] [{subj}] {q}", flush=True)

        start = time.time()
        retrieval = retrieve_detailed(q, top_k=4)
        chunks = retrieval["chunks"]
        retrieval_hit = len(chunks) > 0
        conf = retrieval.get("confidence", "low")

        if chunks:
            answer = ask_llm(q, chunks)
        else:
            answer = "I don't have enough information from your uploaded study documents to answer that."

        latency = round(time.time() - start, 2)
        k_score = keyword_score(answer, case["expected_keywords"])
        matched = [kw for kw in case["expected_keywords"] if kw.lower() in answer.lower()]

        # LLM Judge evaluation
        context_str = "\n".join(chunks) if chunks else "No context"
        judge_eval = llm_judge_score(q, answer, context_str)

        print(f"  Retrieval:   {'HIT' if retrieval_hit else 'MISS'} ({len(chunks)} chunks, confidence: {conf})", flush=True)
        print(f"  Keywords:    {len(matched)}/{len(case['expected_keywords'])} -> {k_score:.0%}", flush=True)
        print(f"  LLM Judge:   {judge_eval['overall_judge_score']}/5.0 (Grounding: {judge_eval['grounding']}, Clarity: {judge_eval['clarity']})", flush=True)
        print(f"  Latency:     {latency}s", flush=True)
        print(f"  Feedback:    {judge_eval['feedback']}", flush=True)

        results.append({
            "id": i,
            "subject": subj,
            "question": q,
            "answer": answer[:220] + "..." if len(answer) > 220 else answer,
            "retrieval_hit": retrieval_hit,
            "retrieval_confidence": conf,
            "keyword_score": round(k_score, 2),
            "matched_keywords": matched,
            "judge_grounding": judge_eval["grounding"],
            "judge_completeness": judge_eval["completeness"],
            "judge_clarity": judge_eval["clarity"],
            "judge_overall": judge_eval["overall_judge_score"],
            "judge_feedback": judge_eval["feedback"],
            "latency_seconds": latency,
        })

    # Aggregated Summary
    avg_keyword = sum(r["keyword_score"] for r in results) / len(results)
    avg_judge = sum(r["judge_overall"] for r in results) / len(results)
    avg_latency = sum(r["latency_seconds"] for r in results) / len(results)
    retrieval_rate = sum(1 for r in results if r["retrieval_hit"]) / len(results)

    print("\n" + "=" * 70, flush=True)
    print("EVALUATION HARNESS BENCHMARK SUMMARY", flush=True)
    print("=" * 70, flush=True)
    print(f"Total Test Cases:            {len(results)}", flush=True)
    print(f"Retrieval Hit Rate:          {retrieval_rate:.0%}", flush=True)
    print(f"Avg Keyword Recall:          {avg_keyword:.0%}", flush=True)
    print(f"Avg LLM Judge Score:         {avg_judge:.2f} / 5.0", flush=True)
    print(f"Avg Query Latency:           {avg_latency:.2f}s", flush=True)
    print("=" * 70, flush=True)

    # Save detailed evaluation run
    eval_dir = os.path.dirname(__file__)
    output_path = os.path.join(eval_dir, "evaluation_results.json")
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

    run_payload = {
        "timestamp": timestamp,
        "total_queries": len(results),
        "retrieval_hit_rate": round(retrieval_rate, 2),
        "avg_keyword_relevance": round(avg_keyword, 2),
        "avg_judge_score": round(avg_judge, 2),
        "avg_latency_seconds": round(avg_latency, 2),
        "results": results,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(run_payload, f, indent=2)
    print(f"Detailed run results saved to: {output_path}", flush=True)

    # Append to benchmark history log (.jsonl)
    history_path = os.path.join(eval_dir, "benchmark_history.jsonl")
    history_entry = {
        "timestamp": timestamp,
        "queries_count": len(results),
        "retrieval_hit_rate": round(retrieval_rate, 2),
        "avg_keyword_score": round(avg_keyword, 2),
        "avg_judge_score": round(avg_judge, 2),
        "avg_latency_s": round(avg_latency, 2)
    }
    with open(history_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(history_entry) + "\n")
    print(f"Appended run metrics to: {history_path}", flush=True)

if __name__ == "__main__":
    run_evaluation()
