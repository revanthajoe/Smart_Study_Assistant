"""
Regression test for real multi-section PDF resume extraction, section isolation,
ChatML stop-token handling, and SSE streaming on live FastAPI server.
"""

import json
import os
import re
import sys
import tempfile
import requests
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.services.document_processor import DocumentProcessor


def create_replica_resume_pdf(pdf_path: str) -> None:
    """Create a realistic PDF resume with right-aligned dates/locations."""
    c = canvas.Canvas(pdf_path, pagesize=letter)
    width, height = letter
    y = height - 45

    def draw_line(left_text: str, right_text: str = "", font="Helvetica", size=9.5, dy=13):
        nonlocal y
        c.setFont(font, size)
        c.drawString(42, y, left_text)
        if right_text:
            c.drawRightString(width - 42, y, right_text)
        y -= dy

    draw_line("REVANTH AJOE", "Chennai, India | +91-8883000000", font="Helvetica-Bold", size=14, dy=18)
    draw_line("EDUCATION", "2022 - 2026", font="Helvetica-Bold", size=11, dy=14)
    draw_line("B.Tech in Artificial Intelligence & Data Science", "CGPA: 8.9/10", font="Helvetica", size=9.5, dy=15)

    draw_line("EXPERIENCE", "Jan 2024 - Present", font="Helvetica-Bold", size=11, dy=14)
    draw_line("Soosai Hardwares - Freelance Full-Stack Developer", "2024 - 2025", font="Helvetica-Bold", size=10, dy=13)
    draw_line("• Built an inventory and billing web application where the shop owner manages stock from a phone.")
    draw_line("• Implemented real-time GST invoice generation and supplier ledger tracking using React and Node.js.")

    y -= 4
    draw_line("PROJECTS", "2024 - 2026", font="Helvetica-Bold", size=11, dy=14)
    draw_line("NexMarket AI", "2025", font="Helvetica-Bold", size=10, dy=13)
    draw_line("• Built an AI-powered demand forecasting and dynamic pricing engine using PyTorch, XGBoost, and FastAPI.")
    draw_line("IntelliLearn", "2025", font="Helvetica-Bold", size=10, dy=13)
    draw_line("• Developed a RAG-based smart study assistant using FAISS, Sentence-Transformers, and Qwen2.5.")
    draw_line("MinuteMaster AI", "2024", font="Helvetica-Bold", size=10, dy=13)
    draw_line("• Created an automated meeting transcription and action-item summarizer with Whisper and React.")

    y -= 4
    draw_line("TECHNICAL SKILLS", "", font="Helvetica-Bold", size=11, dy=14)
    draw_line("Languages: Python, TypeScript, SQL | ML & Backend: PyTorch, XGBoost, FastAPI, FAISS, Docker")

    y -= 4
    draw_line("CERTIFICATIONS", "2025", font="Helvetica-Bold", size=11, dy=14)
    draw_line("• Forage GenAI Powered Data Analytics Job Simulation", "2025")

    c.save()


def stream_query(base_url: str, question: str, file_id: str) -> tuple[str, list]:
    """Call POST /query/stream and collect full streamed text and sources."""
    resp = requests.post(
        f"{base_url}/query/stream",
        json={"question": question, "file_ids": [file_id]},
        stream=True,
        timeout=120,
    )
    assert resp.status_code == 200, f"Stream request failed ({resp.status_code}): {resp.text}"

    tokens = []
    sources = []
    for raw_line in resp.iter_lines(decode_unicode=True):
        if not raw_line or not raw_line.startswith("data: "):
            continue
        payload = json.loads(raw_line[6:])
        if payload.get("error"):
            raise AssertionError(f"Stream error: {payload}")
        if payload.get("token"):
            tokens.append(payload["token"])
        if payload.get("done"):
            sources = payload.get("sources", [])
            break

    return "".join(tokens).strip(), sources


def main():
    base_url = "http://127.0.0.1:8000"
    fd, pdf_path = tempfile.mkstemp(suffix="_Revanth_Resume.pdf")
    os.close(fd)
    uploaded_file_id = None

    try:
        create_replica_resume_pdf(pdf_path)

        # 1. Verify DocumentProcessor PDF extraction
        dp = DocumentProcessor()
        extracted = dp.load_document(pdf_path)
        print("=== EXTRACTED PDF TEXT ===")
        print(extracted)
        print("==========================\n")
        assert "EXPERIENCE" in extracted and "PROJECTS" in extracted and "CERTIFICATIONS" in extracted

        # 2. Verify live backend health
        health = requests.get(f"{base_url}/health", timeout=10)
        assert health.status_code == 200, f"Health check failed: {health.status_code}"
        print(f"Live /health: {health.json()}\n")

        # 3. Upload PDF via POST /upload
        with open(pdf_path, "rb") as f:
            up_res = requests.post(
                f"{base_url}/upload",
                files={"file": ("Revanth Resume.pdf", f, "application/pdf")},
                timeout=60,
            )
        assert up_res.status_code == 200, f"Upload failed: {up_res.text}"
        uploaded_file_id = up_res.json()["file_id"]
        print(f"Uploaded Revanth Resume.pdf -> file_id={uploaded_file_id}\n")

        # 4. Query 1: List the projects name in the resume
        q1 = "List the projects name in the resume"
        ans1, src1 = stream_query(base_url, q1, uploaded_file_id)
        print(f"--- Query 1: {q1} ---")
        print(ans1)
        print(f"[Citations: {len(src1)}]\n")

        ans1_l = ans1.lower()
        assert "nexmarket ai" in ans1_l, "Missing NexMarket AI"
        assert "intellilearn" in ans1_l, "Missing IntelliLearn"
        assert "minutemaster ai" in ans1_l or "minute master ai" in ans1_l, "Missing MinuteMaster AI"
        assert "forage" not in ans1_l, f"Certification leaked into projects list: {ans1}"
        assert "soosai" not in ans1_l, f"Experience leaked into projects list: {ans1}"
        assert "<|im_end|>" not in ans1 and "<|endoftext|>" not in ans1
        assert not re.search(r"(2025,\s*2026|8883)", ans1), f"Number loop detected: {ans1}"

        # 5. Query 2: Explain soosai hardwares project
        q2 = "Explain soosai hardwares project"
        ans2, src2 = stream_query(base_url, q2, uploaded_file_id)
        print(f"--- Query 2: {q2} ---")
        print(ans2)
        print(f"[Citations: {len(src2)}]\n")

        ans2_l = ans2.lower()
        has_exp_section = any("experience" in (s.get("section") or "").lower() for s in src2)
        assert has_exp_section or "experience" in ans2_l or "freelance" in ans2_l, (
            f"Must be attributed to Experience section/role (sources={src2}, ans={ans2})"
        )
        assert "owner" in ans2_l and ("phone" in ans2_l or "smartphone" in ans2_l), (
            f"Must state owner manages stock from a phone: {ans2}"
        )
        assert "built from a phone" not in ans2_l and "built entirely from a phone" not in ans2_l, (
            f"Inverted subject-object relationship detected: {ans2}"
        )
        for forbidden in ("nexmarket", "pytorch", "xgboost", "fastapi"):
            assert forbidden not in ans2_l, f"Cross-section bleed '{forbidden}' in Soosai Hardwares: {ans2}"
        assert "<|im_end|>" not in ans2 and "<|endoftext|>" not in ans2
        assert not re.search(r"(2025,\s*2026|8883)", ans2), f"Number loop detected: {ans2}"

        print("ALL REAL PDF REGRESSION CHECKS PASSED!")
    finally:
        if uploaded_file_id:
            del_res = requests.delete(f"{base_url}/files/{uploaded_file_id}", timeout=10)
            print(f"Cleaned up file_id={uploaded_file_id} (status={del_res.status_code})")
        if os.path.exists(pdf_path):
            os.unlink(pdf_path)


if __name__ == "__main__":
    main()
