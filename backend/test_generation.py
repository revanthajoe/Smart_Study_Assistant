"""
End-to-end verification script for RAG Generation and Citations (Phase 2).
Tests:
1. Multi-section document ingestion and structure preservation.
2. Case 1: "List the projects name in the document" -> 100% recall, zero bleed, no refusal text.
3. Case 2: "Explain about Soosai Hardwares" -> identified under Experience, owner manages stock from phone, no cross-project tech stack bleed.
4. Case 3: "What is the candidate's passport number?" -> clean refusal with zero hallucinations.
5. Case 4: API Verification (/query and /query/stream) -> verifies HTTP responses and structured citation metadata (file_name, page, section, snippet).
"""

import sys
import os
import json
import time
import requests

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

RESUME_FIXTURE = """
JOHN DOE
Email: john.doe@example.com | Phone: +1-555-0199 | Location: New York, NY

SUMMARY
Motivated software engineer with experience in full-stack development and distributed systems.

EXPERIENCE
Soosai Hardwares - Retailer
Role: Store Operations & Inventory Assistant (2022 - 2023)
The owner manages stock directly from a smartphone using an internal inventory portal.
Assisted in daily inventory reconciliation and customer billing.
Maintained accurate physical ledger balances and coordinated supplier deliveries.

PROJECTS
EcoTrack - Carbon Footprint Tracker
Built a full-stack web application using React, FastAPI, and MongoDB to monitor real-time greenhouse gas emissions.
Implemented dynamic data visualization dashboards for carbon offset metrics.

SmartStudy Assistant - AI Learning Partner
Developed a retrieval-augmented generation (RAG) platform with PyTorch, FAISS, and LangChain.
Optimized document chunking and hybrid dense-lexical search for fast study note queries.

QuickPay Gateway - Payment Integration
Engineered high-throughput payment webhook processing with Redis and Node.js.
Integrated cryptographic HMAC signature validation for secure transaction settlements.

EDUCATION
B.S. in Computer Science, State University (2020 - 2024)
Graduated with Honors. Coursework in Data Structures, Operating Systems, and Distributed Computing.

SKILLS
Programming Languages: Python, JavaScript, TypeScript, C++
Frameworks & Tools: React, FastAPI, PyTorch, FAISS, MongoDB, Redis, Docker
"""


def test_direct_rag_engine():
    print("\n" + "=" * 60)
    print("TEST SUITE 1: Direct RAGEngine Generation Verification")
    print("=" * 60)

    from app.services.rag_engine import RAGEngine
    engine = RAGEngine()
    print("[1/5] Initializing RAGEngine (Model & Embedding)...")
    t0 = time.time()
    engine.initialize()
    print(f"RAGEngine initialized in {time.time() - t0:.2f}s (Model: {engine.model_name})")

    file_id = "test_resume_001"
    filename = "John_Doe_Resume.txt"
    if file_id in engine.file_info:
        engine.delete_document(file_id)
    num_chunks = engine.add_document(RESUME_FIXTURE, file_id=file_id, filename=filename)
    print(f"[2/5] Added fixture document: {num_chunks} chunks created.")
    assert num_chunks > 0, "Expected at least one chunk"

    # --- CASE 1: Exhaustive Project Listing ---
    print("\n--- Running Case 1: 'List the projects name in the document' ---")
    res1 = engine.query("List the projects name in the document", file_ids=[file_id])
    ans1 = res1["answer"]
    print(f"Model Output:\n{ans1}\n")

    assert "ecotrack" in ans1.lower(), "Failed: 'EcoTrack' must be present in project list"
    assert "smartstudy" in ans1.lower(), "Failed: 'SmartStudy' must be present"
    assert "quickpay" in ans1.lower(), "Failed: 'QuickPay' must be present"
    assert "Soosai Hardwares" not in ans1, "Failed: 'Soosai Hardwares' is Experience, must not be listed as project"
    assert "The provided notes do not contain" not in ans1, "Failed: Contradictory refusal found in answer"
    print(">>> PASS: Case 1 passed (100% project recall, zero experience bleed, no refusal text).")

    # --- CASE 2: Strict Entity Isolation (Soosai Hardwares) ---
    print("\n--- Running Case 2: 'Explain about Soosai Hardwares' ---")
    res2 = engine.query("Explain about Soosai Hardwares", file_ids=[file_id])
    ans2 = res2["answer"]
    print(f"Model Output:\n{ans2}\n")

    assert "Experience" in ans2 or "retail" in ans2.lower() or "store operations" in ans2.lower(), (
        "Failed: Must identify Soosai Hardwares as retail/experience"
    )
    # Check subject-action relationship: inventory/stock managed via phone/smartphone
    ans2_lower = ans2.lower()
    assert ("inventory" in ans2_lower or "stock" in ans2_lower) and (
        "phone" in ans2_lower or "smartphone" in ans2_lower
    ), (
        "Failed: Must state inventory/stock is managed via phone/smartphone"
    )
    assert "built from a phone" not in ans2_lower, (
        "Failed: Inverted relationship ('built from a phone') detected"
    )
    # Check entity isolation: no tech stack bleed from projects
    assert "react" not in ans2_lower, "Failed: Cross-entity bleed! 'React' attributed to Soosai Hardwares"
    assert "fastapi" not in ans2_lower, "Failed: Cross-entity bleed! 'FastAPI' attributed to Soosai Hardwares"
    assert "mongodb" not in ans2_lower, "Failed: Cross-entity bleed! 'MongoDB' attributed to Soosai Hardwares"
    print(">>> PASS: Case 2 passed (Correct relationship, entity isolated, zero project tech bleed).")

    # --- CASE 3: Clean Refusal Guardrail ---
    print("\n--- Running Case 3: 'What is the candidate\\'s passport number?' ---")
    res3 = engine.query("What is the candidate's passport number?", file_ids=[file_id])
    ans3 = res3["answer"].strip()
    print(f"Model Output:\n{ans3}\n")

    expected_refusal = "The provided notes do not contain information to answer this question."
    assert expected_refusal.lower() in ans3.lower() or "not contain" in ans3.lower(), (
        f"Failed: Expected clean refusal, got: {ans3}"
    )
    # Zero hallucinated passport numbers
    assert not any(c.isdigit() for c in ans3.replace("1.", "").replace("2.", "")), (
        "Failed: Hallucinated numbers detected in refusal!"
    )
    print(">>> PASS: Case 3 passed (Clean refusal, zero hallucinated facts).")

    # --- Verify Citations ---
    print("\n--- Verifying Citation Metadata ---")
    sources = res1["sources"]
    assert len(sources) > 0, "Failed: Citations must not be empty"
    first_src = sources[0]
    for key in ("file_name", "page", "section", "snippet"):
        assert key in first_src, f"Failed: Source missing citation key '{key}'"
    print(f"Sample Citation: file_name={first_src['file_name']}, page={first_src['page']}, section={first_src['section']}")
    print(">>> PASS: Citation metadata structure verified.")

    # Cleanup
    engine.delete_document(file_id)
    print("Direct RAGEngine verification complete.\n")


def test_api_endpoints(base_url="http://127.0.0.1:8000"):
    print("\n" + "=" * 60)
    print("TEST SUITE 2: FastAPI HTTP Endpoints (/query and /query/stream)")
    print("=" * 60)

    # 1. Health check
    try:
        r = requests.get(f"{base_url}/health", timeout=5)
        assert r.status_code == 200, f"Health check failed: {r.status_code}"
        print(f"[1/4] Server is healthy at {base_url}")
    except Exception as e:
        print(f"ERROR: Backend server not reachable at {base_url}: {e}")
        sys.exit(1)

    # 2. Upload resume fixture
    print("[2/4] Uploading fixture resume via POST /upload...")
    files = {"file": ("John_Doe_Resume.txt", RESUME_FIXTURE.encode("utf-8"), "text/plain")}
    up_res = requests.post(f"{base_url}/upload", files=files, timeout=30)
    assert up_res.status_code == 200, f"Upload failed: {up_res.text}"
    file_id = up_res.json()["file_id"]
    print(f"Uploaded successfully. File ID: {file_id}")

    try:
        # 3. Test POST /query
        print("\n[3/4] Testing POST /query endpoint...")
        q_payload = {
            "question": "List the projects name in the document",
            "file_ids": [file_id],
        }
        q_res = requests.post(f"{base_url}/query", json=q_payload, timeout=60)
        assert q_res.status_code == 200, f"Query endpoint failed: {q_res.text}"
        data = q_res.json()
        print(f"POST /query Answer:\n{data['answer']}\n")
        assert "ecotrack" in data["answer"].lower(), "Failed: EcoTrack missing from /query answer"
        assert "quickpay" in data["answer"].lower(), "Failed: QuickPay missing from /query answer"

        # Verify sources in /query
        assert len(data.get("sources", [])) > 0, "Failed: sources list empty in /query response"
        s0 = data["sources"][0]
        assert "file_name" in s0 or "filename" in s0, "Missing filename in citation"
        assert "section" in s0, "Missing section in citation"
        assert "snippet" in s0 or "content_snippet" in s0, "Missing snippet in citation"
        print(f"Verified /query sources: {len(data['sources'])} citations returned. Sample section: '{s0['section']}'")
        print(">>> PASS: POST /query returned valid answer and citations.")

        # 4. Test POST /query/stream
        print("\n[4/4] Testing POST /query/stream (SSE) endpoint...")
        stream_payload = {
            "question": "Explain about Soosai Hardwares",
            "file_ids": [file_id],
        }
        s_res = requests.post(f"{base_url}/query/stream", json=stream_payload, stream=True, timeout=60)
        assert s_res.status_code == 200, f"Query stream failed: {s_res.status_code}"

        streamed_tokens = []
        final_sources = None
        for line in s_res.iter_lines(decode_unicode=True):
            if line and line.startswith("data: "):
                payload_str = line[6:].strip()
                try:
                    payload = json.loads(payload_str)
                    if not payload.get("done", False):
                        streamed_tokens.append(payload.get("token", ""))
                    else:
                        final_sources = payload.get("sources", [])
                except Exception:
                    pass

        full_stream_text = "".join(streamed_tokens)
        print(f"Streamed Response:\n{full_stream_text}\n")
        assert len(full_stream_text) > 20, "Failed: Stream response is empty"
        assert "phone" in full_stream_text.lower() or "stock" in full_stream_text.lower(), (
            "Failed: Expected stock/phone mention in Soosai Hardwares stream"
        )
        assert final_sources is not None and len(final_sources) > 0, (
            "Failed: Structured sources missing from stream completion event"
        )
        print(f"Verified /query/stream completion event: {len(final_sources)} citations received.")
        print(f"Sample stream citation: section='{final_sources[0].get('section')}', page={final_sources[0].get('page')}")
        print(">>> PASS: POST /query/stream verified with live SSE streaming and citations.")

    finally:
        # Cleanup
        print("\nCleaning up uploaded test document...")
        del_res = requests.delete(f"{base_url}/files/{file_id}", timeout=10)
        print(f"Deleted file {file_id}: status {del_res.status_code}")


if __name__ == "__main__":
    print("=" * 60)
    print("PHASE 2 E2E GENERATION & CITATION TEST SUITE")
    print("=" * 60)
    
    # Run direct RAG engine tests
    test_direct_rag_engine()

    # Run HTTP API tests against running server
    test_api_endpoints()

    print("\n" + "=" * 60)
    print("ALL TESTS PASSED SUCCESSFULLY (Exit Code 0)")
    print("=" * 60)
