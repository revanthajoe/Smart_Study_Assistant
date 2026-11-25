"""
Standalone verification script for RAG retrieval in Smart_Study_Assistant.
Tests:
1. Section isolation on a multi-section structured document fixture.
2. Exhaustive retrieval ("List all projects") returning 100% of listed items.
3. Clean deletion verifying zero stale vectors/chunks remain after DELETE for a file_id.
"""

import os
import sys
import uuid
import logging
from typing import List

# Ensure backend root is on sys.path
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Set device to cuda if available, else cpu
import torch
os.environ["DEVICE"] = "cuda" if torch.cuda.is_available() else "cpu"

from app.services.rag_engine import RAGEngine
from app.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("test_retrieval")

# Multi-section structured document fixture (representing structured resume/cv/report)
STRUCTURED_FIXTURE = """John Doe
Senior Software Engineer
john.doe@example.com | +1 (555) 019-2834 | San Francisco, CA

PROFESSIONAL SUMMARY
Results-driven software engineer with over 8 years of experience building high-throughput distributed systems, scalable microservices, and modern AI/ML data processing pipelines. Passionate about cloud-native infrastructure, developer tooling, and clean maintainable code.

EXPERIENCE
Staff Software Engineer - CloudScale Systems (2022 - Present)
- Architected a distributed streaming data pipeline handling 250,000 events/second using Kafka and Go.
- Led migration of 40 microservices to Kubernetes, reducing deployment time by 65%.
- Mentored 8 junior and mid-level engineers across two agile teams.

Senior Backend Engineer - DataCorp Technologies (2019 - 2022)
- Designed and maintained REST and GraphQL APIs serving 3 million active monthly users.
- Optimized PostgreSQL database indexes and Redis caching, cutting average p99 query latency from 320ms to 45ms.
- Implemented OAuth2 and JWT authentication framework across all microservices.

Software Engineer - StartupLab (2017 - 2019)
- Developed asynchronous task workers in Python and Celery.
- Built automated continuous integration pipelines with GitHub Actions.

PROJECTS
Project Alpha: Real-time fraud detection engine capable of scoring transactions under 10ms with 99.4% precision using XGBoost and Redis.
Project Beta: Open-source distributed caching library in Python with consistent hashing, peer discovery, and over 1,200 GitHub stars.
Project Gamma: Automated Kubernetes cluster provisioning CLI that bootstraps production-ready clusters in 5 minutes across multi-cloud environments.
Project Delta: Intelligent RAG study assistant with structure-aware chunking, hybrid BM25 retrieval, and local LLM acceleration.

CERTIFICATIONS
- AWS Certified Solutions Architect Professional (2023)
- Certified Kubernetes Administrator - CKA (2022)
- HashiCorp Certified Terraform Associate (2021)
- Google Cloud Professional Data Engineer (2020)

EDUCATION
Master of Science in Computer Science
University of California, Berkeley (2015 - 2017)

Bachelor of Science in Computer Engineering
University of Illinois Urbana-Champaign (2011 - 2015)
"""


def test_section_isolation(engine: RAGEngine) -> str:
    """
    Test 1: Section Isolation
    Verifies that section boundaries (EXPERIENCE, PROJECTS, CERTIFICATIONS, EDUCATION)
    are strictly respected and that no chunk contains content from more than one section.
    """
    logger.info("=== TEST 1: Section Isolation on Structured Document ===")
    file_id = str(uuid.uuid4())
    filename = "test_resume.txt"

    chunk_count = engine.add_document(STRUCTURED_FIXTURE, file_id, filename)
    assert chunk_count > 0, "No chunks were created!"

    file_chunks = [m for m in engine.chunks_metadata if m["file_id"] == file_id]
    logger.info(f"Created {len(file_chunks)} structure-aware chunks.")

    # Distinct content keywords unique to each section
    experience_markers = ["CloudScale Systems", "DataCorp Technologies", "StartupLab", "events/second"]
    project_markers = ["Project Alpha", "Project Beta", "Project Gamma", "Project Delta"]
    cert_markers = ["AWS Certified", "Certified Kubernetes Administrator", "HashiCorp Certified", "Google Cloud Professional"]
    education_markers = ["University of California, Berkeley", "University of Illinois Urbana-Champaign"]

    violations = []
    for c in file_chunks:
        content = c["content"]
        raw = c["raw_content"]
        section = c.get("section", "")

        # Verify structural header format
        expected_header = f"[Document: {filename} | Page: {c['page_number']} | Section: {section}]"
        assert content.startswith(expected_header), (
            f"Chunk header mismatch! Expected prefix: '{expected_header}', got: '{content[:80]}...'"
        )

        has_exp = any(m in raw for m in experience_markers)
        has_proj = any(m in raw for m in project_markers)
        has_cert = any(m in raw for m in cert_markers)
        has_edu = any(m in raw for m in education_markers)

        # Count how many distinct sections bled into this chunk
        active_sections = sum([has_exp, has_proj, has_cert, has_edu])
        if active_sections > 1:
            sections_found = []
            if has_exp: sections_found.append("EXPERIENCE")
            if has_proj: sections_found.append("PROJECTS")
            if has_cert: sections_found.append("CERTIFICATIONS")
            if has_edu: sections_found.append("EDUCATION")
            violations.append(f"Chunk {c['id']} contaminated with multiple sections: {sections_found}")

    if violations:
        for v in violations:
            logger.error(v)
        raise AssertionError(f"Section isolation failed! Found {len(violations)} contaminated chunks.")

    logger.info("PASSED: 100% Section isolation confirmed. Zero cross-section bleed detected.")
    return file_id


def test_exhaustive_retrieval(engine: RAGEngine, file_id: str):
    """
    Test 2: Exhaustive Retrieval ("List all projects")
    Verifies that exhaustive queries recall 100% of the listed items
    (Project Alpha, Project Beta, Project Gamma, Project Delta).
    """
    logger.info("=== TEST 2: Exhaustive Retrieval & 100% Recall ===")

    query = "List all projects mentioned in the notes."
    result = engine.query(query, file_ids=[file_id])

    answer = result.get("answer", "")
    sources = result.get("sources", [])
    intent = result.get("intent", "")

    logger.info(f"Detected Intent: {intent}")
    logger.info(f"Sources retrieved: {len(sources)}")
    logger.info(f"Generated Answer:\n{answer}")

    expected_projects = [
        "Project Alpha",
        "Project Beta",
        "Project Gamma",
        "Project Delta",
    ]

    # Verify context recall (all projects were provided to LLM)
    context_chunks, _, _ = engine._retrieve_context(query, file_ids=[file_id])
    all_context_text = "\n".join(context_chunks)

    missing_in_context = [p for p in expected_projects if p not in all_context_text]
    assert not missing_in_context, f"Context missed projects: {missing_in_context}"
    logger.info("PASSED: 100% context recall - all 4 projects present in retrieved context.")

    # Verify answer recall (LLM included projects)
    found_in_answer = [p for p in expected_projects if p.lower() in answer.lower()]
    recall_rate = len(found_in_answer) / len(expected_projects) * 100
    logger.info(f"Answer recall: {len(found_in_answer)}/{len(expected_projects)} projects ({recall_rate:.1f}%)")

    assert len(found_in_answer) == len(expected_projects), (
        f"Answer omitted projects! Found: {found_in_answer}, Expected: {expected_projects}"
    )

    logger.info("PASSED: 100% answer recall on exhaustive list query.")


def test_clean_deletion(engine: RAGEngine, file_id: str):
    """
    Test 3: Clean Deletion
    Verifies that DELETE removes 100% of vectors, chunks, and metadata for file_id,
    leaving zero stale vectors or orphaned docstore entries.
    """
    logger.info("=== TEST 3: Clean FAISS File Deletion ===")

    assert file_id in engine.file_info, "file_id not present before deletion"
    chunks_before = len(engine.chunks_metadata)
    assert chunks_before > 0, "No chunks present before deletion"

    # Delete the document
    success = engine.delete_document(file_id)
    assert success, "delete_document returned False"

    # Assert metadata is completely cleared
    remaining_chunks = [m for m in engine.chunks_metadata if m["file_id"] == file_id]
    assert len(remaining_chunks) == 0, f"Stale metadata remaining: {len(remaining_chunks)} chunks"
    assert file_id not in engine.file_info, "file_id still in file_info"
    assert file_id not in engine.file_status, "file_id still in file_status"

    # Assert FAISS index vector count
    total_vectors = engine.vector_store.index.ntotal
    assert total_vectors == len(engine.chunks_metadata), (
        f"FAISS index desync! Index has {total_vectors} vectors, but metadata has {len(engine.chunks_metadata)}"
    )

    # If all docs deleted, index must be 0
    if not engine.chunks_metadata:
        assert total_vectors == 0, f"FAISS index ntotal is {total_vectors}, expected 0"

    # Verify query returns safe empty response without crash
    query_result = engine.query("What are the projects?")
    assert query_result["intent"] in ("no_documents", "ask_question"), f"Unexpected intent: {query_result['intent']}"
    assert "No documents have been uploaded yet" in query_result["answer"] or not query_result["sources"], (
        f"Unexpected answer on empty index: {query_result['answer']}"
    )

    logger.info("PASSED: Clean deletion confirmed. 0 stale chunks, 0 stale vectors remaining.")


def test_large_document_hybrid_retrieval(engine: RAGEngine):
    """
    Test 4: Intent-Aware Hybrid Retrieval for Large Documents (> 2,500 tokens)
    Verifies that when documents exceed the 2,500 token limit:
    - Exhaustive intent triggers dynamic top_k expansion (up to 12).
    - BM25 lexical search combines with dense FAISS vectors.
    - Specific proper nouns are retrieved without omission.
    """
    logger.info("=== TEST 4: Large Document Hybrid Retrieval (> 2500 tokens) ===")

    # Generate a large document (> 2,500 tokens / 10,000 chars) with 30 chapters
    sections = []
    for i in range(1, 31):
        sections.append(f"""CHAPTER {i}: TOPIC ANALYSIS {i}
This chapter covers foundational aspects of computer systems and architecture number {i}.
Distributed consensus algorithms like Paxos and Raft are critical for maintaining state across replicas.
Detailed metrics for system {i} include network throughput, memory pressure, and thread pool exhaustion.
Analysis demonstrates that load balancing with consistent hashing improves node distribution significantly.
Additional operational considerations for cluster {i} require monitoring CPU throttling and disk I/O wait.
""")

    # Inject a unique proper-noun section in the middle
    sections.append("""SPECIAL HONORS & AWARDS
- ACM Turing Dissertation Award Finalist in Distributed Systems
- IEEE Cloud Computing Innovation Prize for UltraCache Protocol
- National Science Foundation Research Fellowship
""")

    large_doc = "\n".join(sections)
    file_id = str(uuid.uuid4())
    filename = "large_distributed_systems_handbook.txt"

    chunk_count = engine.add_document(large_doc, file_id, filename)
    info = engine.file_info[file_id]
    logger.info(f"Ingested large document: {info['token_count']} tokens, {info['char_count']} chars, {chunk_count} chunks")
    assert info["token_count"] > 2500 and info["char_count"] > 10000, (
        f"Document must exceed short-document threshold (got {info['token_count']} tokens, {info['char_count']} chars)"
    )

    # Query with exhaustive intent targeting the unique section
    query = "List all awards and honors received"
    context_chunks, sources, intent = engine._retrieve_context(query, file_ids=[file_id])

    logger.info(f"Retrieved {len(context_chunks)} chunks for exhaustive query (Intent: {intent})")
    assert intent == "request_exhaustive", f"Expected request_exhaustive intent, got {intent}"
    assert len(context_chunks) > settings.TOP_K_RESULTS, (
        f"Exhaustive retrieval should expand top_k (got {len(context_chunks)}, default is {settings.TOP_K_RESULTS})"
    )

    combined_context = "\n".join(context_chunks)
    assert "ACM Turing Dissertation Award" in combined_context, "Hybrid retrieval missed exact proper noun 'ACM Turing Dissertation Award'"
    assert "UltraCache Protocol" in combined_context, "Hybrid retrieval missed 'UltraCache Protocol'"

    # Clean up the large document
    engine.delete_document(file_id)
    assert file_id not in engine.file_info
    logger.info("PASSED: Large document hybrid retrieval verified with BM25 + dense FAISS.")


def main():
    logger.info("Initializing RAGEngine for test suite...")
    engine = RAGEngine()
    engine.initialize()
    logger.info("RAGEngine initialized successfully.")

    try:
        # Run tests in sequence
        file_id = test_section_isolation(engine)
        test_exhaustive_retrieval(engine, file_id)
        test_clean_deletion(engine, file_id)
        test_large_document_hybrid_retrieval(engine)

        print("\n" + "=" * 60)
        print("ALL TESTS PASSED SUCCESSFULLY! (4/4)")
        print("1. Section Isolation: PASSED (Zero cross-section chunk bleed)")
        print("2. Exhaustive Retrieval: PASSED (100% recall on projects)")
        print("3. Clean Deletion: PASSED (Zero stale vectors/chunks)")
        print("4. Hybrid Retrieval (>2.5k tokens): PASSED (BM25 + Dense FAISS)")
        print("=" * 60 + "\n")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Test suite failed with exception: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
