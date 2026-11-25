"""
Automated RAG Evaluation Benchmark Runner for Smart_Study_Assistant.

Measures:
- Retrieval Recall (% of expected facts present in retrieved chunks)
- Answer Fact Recall (% of expected facts present in generated answer)
- Cross-Entity Bleed Rate (% of entity-isolated queries leaking forbidden distractors)
- Refusal Accuracy (% accuracy distinguishing answerable vs. unanswerable queries)
- Median Retrieval Latency (ms) & Median End-to-End Generation Latency (ms)

Usage:
    python backend/eval/run_eval.py
    python backend/eval/run_eval.py --api --base-url http://127.0.0.1:8000
"""

import argparse
import json
import logging
import os
import statistics
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure backend root is on sys.path
EVAL_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EVAL_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("rag_eval")

REFUSAL_MARKERS = (
    "the provided notes do not contain",
    "does not contain information to answer",
    "do not contain information to answer",
    "not mentioned in the provided",
)


def has_refusal(text: str) -> bool:
    """Return True if the generated output contains a refusal phrase."""
    lower = text.lower()
    return any(marker in lower for marker in REFUSAL_MARKERS)


def compute_fact_recall(text: str, expected_facts: List[str]) -> Optional[float]:
    """Compute fraction of expected_facts present (case-insensitive) in text."""
    if not expected_facts:
        return None
    lower = text.lower()
    hits = sum(1 for fact in expected_facts if fact.lower() in lower)
    return hits / len(expected_facts)


def detect_bleed(text: str, forbidden_distractors: List[str]) -> List[str]:
    """Return list of forbidden_distractors found in generated text."""
    if not forbidden_distractors:
        return []
    lower = text.lower()
    return [d for d in forbidden_distractors if d.lower() in lower]


def evaluate_direct(dataset: Dict[str, Any]) -> Dict[str, Any]:
    """Run benchmark directly against RAGEngine."""
    import torch

    os.environ.setdefault("DEVICE", "cuda" if torch.cuda.is_available() else "cpu")
    from app.services.rag_engine import RAGEngine

    engine = RAGEngine()
    logger.info("Initializing RAGEngine for benchmark...")
    t_init = time.perf_counter()
    engine.initialize()
    init_ms = (time.perf_counter() - t_init) * 1000.0
    logger.info(f"RAGEngine initialized in {init_ms:.1f} ms (model={engine.model_name})")

    doc_map: Dict[str, str] = {}  # dataset doc_id -> engine file_id
    doc_stats: List[Dict[str, Any]] = []
    query_results: List[Dict[str, Any]] = []

    try:
        # 1. Ingest benchmark documents
        for doc in dataset["documents"]:
            file_id = f"eval_{doc['doc_id']}_{uuid.uuid4().hex[:8]}"
            chunk_count = engine.add_document(doc["content"], file_id, doc["filename"])
            info = engine.file_info.get(file_id, {})
            doc_map[doc["doc_id"]] = file_id
            doc_stats.append({
                "doc_id": doc["doc_id"],
                "filename": doc["filename"],
                "category": doc["category"],
                "chunk_count": chunk_count,
                "token_count": info.get("token_count", 0),
                "char_count": info.get("char_count", len(doc["content"])),
                "bypass_active": (
                    info.get("token_count", 0) <= 2500
                    or info.get("char_count", 0) <= 10000
                ),
            })
            logger.info(
                f"Ingested {doc['filename']} ({doc['doc_id']}): "
                f"{chunk_count} chunks, {info.get('token_count', 0)} tokens"
            )

        # 2. Execute evaluation queries
        for q in dataset["queries"]:
            qid = q["query_id"]
            file_id = doc_map[q["doc_id"]]
            question = q["query"]

            # Measure retrieval latency separately
            t_ret0 = time.perf_counter()
            context_chunks, sources, intent = engine._retrieve_context(
                question, file_ids=[file_id]
            )
            retrieval_ms = (time.perf_counter() - t_ret0) * 1000.0

            # Measure end-to-end query latency (retrieval + generation)
            t_e2e0 = time.perf_counter()
            result = engine.query(question, file_ids=[file_id])
            e2e_ms = (time.perf_counter() - t_e2e0) * 1000.0

            answer = result.get("answer", "")
            retrieved_text = "\n".join(context_chunks)
            retrieved_sections = [s.get("section", "") for s in sources]

            expected_facts = q.get("expected_facts", [])
            forbidden = q.get("forbidden_distractors", [])
            answerable = q.get("answerable", True)

            ret_recall = compute_fact_recall(retrieved_text, expected_facts)
            ans_recall = compute_fact_recall(answer, expected_facts)
            leaked = detect_bleed(answer, forbidden)
            bleed_detected = len(leaked) > 0 if forbidden else None

            refused = has_refusal(answer)
            if answerable:
                refusal_correct = not refused
            else:
                refusal_correct = refused and (len(leaked) == 0)

            logger.info(
                f"[{qid}] ({q['category']}) | ret_recall={ret_recall} | "
                f"ans_recall={ans_recall} | bleed={leaked} | refusal_ok={refusal_correct} | "
                f"e2e={e2e_ms:.1f}ms"
            )

            query_results.append({
                "query_id": qid,
                "doc_id": q["doc_id"],
                "category": q["category"],
                "query": question,
                "answerable": answerable,
                "intent": intent,
                "retrieved_chunks_count": len(context_chunks),
                "retrieved_sections": retrieved_sections,
                "expected_facts": expected_facts,
                "retrieval_recall": ret_recall,
                "answer_fact_recall": ans_recall,
                "forbidden_distractors": forbidden,
                "leaked_distractors": leaked,
                "bleed_detected": bleed_detected,
                "refusal_detected": refused,
                "refusal_correct": refusal_correct,
                "retrieval_latency_ms": round(retrieval_ms, 2),
                "e2e_latency_ms": round(e2e_ms, 2),
                "answer": answer,
            })

    finally:
        # 3. Clean up all ingested test documents
        logger.info("Cleaning up ingested evaluation documents from RAGEngine...")
        for doc_id, file_id in doc_map.items():
            deleted = engine.delete_document(file_id)
            logger.info(f"Deleted {doc_id} ({file_id}): {deleted}")

        assert engine.total_documents == 0, (
            f"Vector store not clean! Remaining docs: {engine.total_documents}"
        )
        assert engine.total_chunks == 0, (
            f"Vector store not clean! Remaining chunks: {engine.total_chunks}"
        )
        logger.info("Vector store cleanup verified: 0 documents, 0 chunks remaining.")

    return {
        "mode": "direct",
        "model_name": engine.model_name,
        "documents": doc_stats,
        "results": query_results,
    }


def evaluate_api(dataset: Dict[str, Any], base_url: str) -> Dict[str, Any]:
    """Run benchmark over HTTP against a running FastAPI server."""
    import requests

    health = requests.get(f"{base_url}/health", timeout=5)
    health.raise_for_status()

    doc_map: Dict[str, str] = {}
    doc_stats: List[Dict[str, Any]] = []
    query_results: List[Dict[str, Any]] = []

    try:
        for doc in dataset["documents"]:
            files = {
                "file": (
                    doc["filename"],
                    doc["content"].encode("utf-8"),
                    "text/plain",
                )
            }
            res = requests.post(f"{base_url}/upload", files=files, timeout=30)
            res.raise_for_status()
            payload = res.json()
            file_id = payload["file_id"]
            doc_map[doc["doc_id"]] = file_id
            doc_stats.append({
                "doc_id": doc["doc_id"],
                "filename": doc["filename"],
                "category": doc["category"],
                "chunk_count": payload.get("chunk_count", 0),
                "char_count": len(doc["content"]),
            })

        for q in dataset["queries"]:
            qid = q["query_id"]
            file_id = doc_map[q["doc_id"]]
            question = q["query"]

            t0 = time.perf_counter()
            res = requests.post(
                f"{base_url}/query",
                json={"question": question, "file_ids": [file_id]},
                timeout=90,
            )
            res.raise_for_status()
            e2e_ms = (time.perf_counter() - t0) * 1000.0
            data = res.json()

            answer = data.get("answer", "")
            sources = data.get("sources", [])
            retrieved_text = "\n".join(
                s.get("snippet") or s.get("content_snippet", "") for s in sources
            )
            retrieved_sections = [s.get("section", "") for s in sources]

            expected_facts = q.get("expected_facts", [])
            forbidden = q.get("forbidden_distractors", [])
            answerable = q.get("answerable", True)

            ret_recall = compute_fact_recall(retrieved_text, expected_facts)
            ans_recall = compute_fact_recall(answer, expected_facts)
            leaked = detect_bleed(answer, forbidden)
            bleed_detected = len(leaked) > 0 if forbidden else None

            refused = has_refusal(answer)
            refusal_correct = (not refused) if answerable else (refused and len(leaked) == 0)

            query_results.append({
                "query_id": qid,
                "doc_id": q["doc_id"],
                "category": q["category"],
                "query": question,
                "answerable": answerable,
                "intent": data.get("metadata", {}).get("intent", "unknown"),
                "retrieved_chunks_count": len(sources),
                "retrieved_sections": retrieved_sections,
                "expected_facts": expected_facts,
                "retrieval_recall": ret_recall,
                "answer_fact_recall": ans_recall,
                "forbidden_distractors": forbidden,
                "leaked_distractors": leaked,
                "bleed_detected": bleed_detected,
                "refusal_detected": refused,
                "refusal_correct": refusal_correct,
                "retrieval_latency_ms": None,
                "e2e_latency_ms": round(e2e_ms, 2),
                "answer": answer,
            })

    finally:
        for file_id in doc_map.values():
            try:
                requests.delete(f"{base_url}/files/{file_id}", timeout=10)
            except Exception as exc:
                logger.warning(f"Failed to delete {file_id}: {exc}")

    return {
        "mode": "api",
        "model_name": "remote_api",
        "documents": doc_stats,
        "results": query_results,
    }


def compute_aggregates(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Compute aggregate benchmark metrics from per-query results."""
    ret_recalls = [
        r["retrieval_recall"] for r in results if r["retrieval_recall"] is not None
    ]
    ans_recalls = [
        r["answer_fact_recall"] for r in results if r["answer_fact_recall"] is not None
    ]
    bleed_checks = [
        r["bleed_detected"] for r in results if r["bleed_detected"] is not None
    ]
    refusal_checks = [r["refusal_correct"] for r in results]
    ret_latencies = [
        r["retrieval_latency_ms"]
        for r in results
        if r["retrieval_latency_ms"] is not None
    ]
    e2e_latencies = [
        r["e2e_latency_ms"] for r in results if r["e2e_latency_ms"] is not None
    ]

    retrieval_recall_pct = (
        round(statistics.mean(ret_recalls) * 100.0, 2) if ret_recalls else 0.0
    )
    answer_fact_recall_pct = (
        round(statistics.mean(ans_recalls) * 100.0, 2) if ans_recalls else 0.0
    )
    bleed_rate_pct = (
        round((sum(1 for b in bleed_checks if b) / len(bleed_checks)) * 100.0, 2)
        if bleed_checks
        else 0.0
    )
    refusal_accuracy_pct = (
        round((sum(1 for ok in refusal_checks if ok) / len(refusal_checks)) * 100.0, 2)
        if refusal_checks
        else 0.0
    )
    median_retrieval_ms = (
        round(statistics.median(ret_latencies), 2) if ret_latencies else None
    )
    median_e2e_ms = round(statistics.median(e2e_latencies), 2) if e2e_latencies else 0.0

    return {
        "total_queries": len(results),
        "answerable_queries": sum(1 for r in results if r["answerable"]),
        "unanswerable_queries": sum(1 for r in results if not r["answerable"]),
        "entity_isolated_queries": len(bleed_checks),
        "retrieval_recall_pct": retrieval_recall_pct,
        "answer_fact_recall_pct": answer_fact_recall_pct,
        "cross_entity_bleed_rate_pct": bleed_rate_pct,
        "refusal_accuracy_pct": refusal_accuracy_pct,
        "median_retrieval_latency_ms": median_retrieval_ms,
        "median_e2e_latency_ms": median_e2e_ms,
    }


def print_markdown_summary(
    aggregates: Dict[str, Any],
    doc_stats: List[Dict[str, Any]],
    model_name: str,
) -> None:
    """Print formatted Markdown benchmark summary to stdout."""
    ret_lat_str = (
        f"{aggregates['median_retrieval_latency_ms']:.2f} ms"
        if aggregates["median_retrieval_latency_ms"] is not None
        else "N/A (API mode)"
    )

    print("\n" + "=" * 72)
    print(f"RAG EVALUATION BENCHMARK SUMMARY (Model: {model_name})")
    print("=" * 72)
    print("\n### Document Corpus Summary\n")
    print("| Doc ID | Filename | Category | Chunks | Tokens | Mode |")
    print("| :--- | :--- | :--- | :---: | :---: | :--- |")
    for d in doc_stats:
        mode = "Full-Context Bypass" if d.get("bypass_active") else "Hybrid BM25+FAISS"
        print(
            f"| {d['doc_id']} | {d['filename']} | {d['category']} | "
            f"{d['chunk_count']} | {d.get('token_count', 'N/A')} | {mode} |"
        )

    print("\n### Aggregate Benchmark Metrics\n")
    print("| Metric | Measured Value | Target | Status |")
    print("| :--- | :---: | :---: | :---: |")

    ret_ok = aggregates["retrieval_recall_pct"] >= 95.0
    bleed_ok = aggregates["cross_entity_bleed_rate_pct"] == 0.0
    ref_ok = aggregates["refusal_accuracy_pct"] == 100.0

    print(
        f"| Retrieval Recall | {aggregates['retrieval_recall_pct']:.2f}% | >= 95.00% | "
        f"{'PASS' if ret_ok else 'FAIL'} |"
    )
    print(
        f"| Answer Fact Recall | {aggregates['answer_fact_recall_pct']:.2f}% | - | INFO |"
    )
    print(
        f"| Cross-Entity Bleed Rate | {aggregates['cross_entity_bleed_rate_pct']:.2f}% | 0.00% | "
        f"{'PASS' if bleed_ok else 'FAIL'} |"
    )
    print(
        f"| Refusal Accuracy | {aggregates['refusal_accuracy_pct']:.2f}% | 100.00% | "
        f"{'PASS' if ref_ok else 'FAIL'} |"
    )
    print(f"| Median Retrieval Latency | {ret_lat_str} | - | INFO |")
    print(
        f"| Median End-to-End Latency | {aggregates['median_e2e_latency_ms']:.2f} ms | - | INFO |"
    )
    print()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Smart_Study_Assistant RAG evaluation")
    parser.add_argument(
        "--dataset",
        type=Path,
        default=EVAL_DIR / "eval_dataset.json",
        help="Path to evaluation dataset JSON",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=EVAL_DIR / "eval_report.json",
        help="Path to write evaluation report JSON",
    )
    parser.add_argument(
        "--api",
        action="store_true",
        help="Run evaluation against running HTTP API instead of direct RAGEngine",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default="http://127.0.0.1:8000",
        help="Base URL when --api is enabled",
    )
    args = parser.parse_args()

    with args.dataset.open("r", encoding="utf-8") as f:
        dataset = json.load(f)

    if args.api:
        run_data = evaluate_api(dataset, args.base_url)
    else:
        run_data = evaluate_direct(dataset)

    aggregates = compute_aggregates(run_data["results"])

    report = {
        "dataset_name": dataset.get("dataset_name"),
        "version": dataset.get("version"),
        "mode": run_data["mode"],
        "model_name": run_data["model_name"],
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "aggregate_metrics": aggregates,
        "documents": run_data["documents"],
        "per_query_diagnostics": run_data["results"],
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    logger.info(f"Saved evaluation report to {args.output}")

    print_markdown_summary(aggregates, run_data["documents"], run_data["model_name"])

    passed = (
        aggregates["retrieval_recall_pct"] >= 95.0
        and aggregates["cross_entity_bleed_rate_pct"] == 0.0
        and aggregates["refusal_accuracy_pct"] == 100.0
    )
    if not passed:
        logger.error("Benchmark acceptance criteria NOT met!")
        return 1

    logger.info("Benchmark acceptance criteria PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
