"""
RAG Engine service.
Handles embeddings, vector storage, structure-aware chunking, intent detection,
hybrid retrieval (dense FAISS + BM25), and LLM generation.
All CPU-bound operations are designed to be called via asyncio.to_thread().
"""

import os
import re
import json
import logging
import uuid
import asyncio
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, AsyncGenerator

import numpy as np
import torch
import faiss
from rank_bm25 import BM25Okapi
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.docstore.in_memory import InMemoryDocstore
from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
    BitsAndBytesConfig,
    TextIteratorStreamer,
)
from huggingface_hub import InferenceClient

from app.config import settings

logger = logging.getLogger(__name__)

# Suppress tokenizer parallelism warnings
os.environ["TOKENIZERS_PARALLELISM"] = "false"


class RAGEngine:
    """
    Encapsulates the entire RAG pipeline: embeddings, vector store,
    structure-aware chunking, short-doc bypass, hybrid retrieval, and LLM generation.
    Supports Hugging Face Inference API and local 4-bit accelerated models.
    """

    def __init__(self):
        self.vector_store: Optional[FAISS] = None
        self.embedding_model = None
        self.embedding_dimension: int = 384
        self.model = None
        self.tokenizer = None
        self.model_name: str = ""
        self.hf_client: Optional[InferenceClient] = None
        self.use_hf_api: bool = False

        # Document tracking
        self.chunks_metadata: List[Dict[str, Any]] = []
        self.file_status: Dict[str, str] = {}
        # file_id -> {filename, chunk_count, status, token_count, char_count}
        self.file_info: Dict[str, Dict[str, Any]] = {}

        # Persistence directory for FAISS index & metadata
        default_store_dir = Path(__file__).resolve().parent.parent.parent / "data" / "vector_store"
        self.persist_dir = Path(os.getenv("VECTOR_STORE_DIR", str(default_store_dir)))

        # Threading lock for concurrent access to the vector store
        import threading as _threading
        self._lock = _threading.Lock()

        # Cached BM25 index (rebuilt on add/delete, reused on queries)
        self._bm25 = None

        # Text splitter config for sub-splitting large sections
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
        )

    def initialize(self) -> None:
        """Initialize embedding model, vector store, and LLM. Call once on startup."""
        logger.info("Initializing RAG engine...")

        device = settings.DEVICE
        logger.info(f"Using device: {device}")

        # Load embedding model explicitly on target device (CUDA for NVIDIA GPU)
        model_kwargs = {"device": device} if device.startswith("cuda") else {}
        self.embedding_model = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL,
            model_kwargs=model_kwargs,
        )

        # Auto-detect embedding dimension from the model
        sample_embedding = self.embedding_model.embed_query("test")
        self.embedding_dimension = len(sample_embedding)
        logger.info(f"Detected embedding dimension: {self.embedding_dimension}")

        # Initialize empty FAISS index, then load persisted state if present
        self._reset_empty_index()
        self._load_persisted_state()

        # Check Hugging Face Inference API configuration
        hf_token = getattr(settings, "HF_TOKEN", "") or os.getenv("HF_TOKEN", "")
        if hf_token and hf_token.strip() and hf_token != "your_huggingface_token_here":
            try:
                logger.info(f"Connecting to Hugging Face Inference API for {settings.LLM_MODEL}...")
                self.hf_client = InferenceClient(
                    model=settings.LLM_MODEL,
                    token=hf_token.strip(),
                    timeout=30,
                )
                self.model_name = settings.LLM_MODEL
                self.use_hf_api = True
                # Load tokenizer for token counting and context budgeting
                self.tokenizer = AutoTokenizer.from_pretrained(settings.LLM_MODEL)
                logger.info(f"Hugging Face Inference API client ready for {settings.LLM_MODEL}")
            except Exception as e:
                logger.warning(f"Failed to initialize Hugging Face Inference API ({e}), falling back to local model")
                self.use_hf_api = False

        # Load local model if HF API is not active
        if not self.use_hf_api:
            self.model_name = settings.FALLBACK_LLM_MODEL
            logger.info(f"Loading local LLM: {self.model_name} on {device} (4-bit: {settings.LOAD_IN_4BIT})...")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)

            if device.startswith("cuda") and getattr(settings, "LOAD_IN_4BIT", True):
                try:
                    bnb_config = BitsAndBytesConfig(
                        load_in_4bit=True,
                        bnb_4bit_compute_dtype=torch.float16,
                    )
                    self.model = AutoModelForCausalLM.from_pretrained(
                        self.model_name,
                        quantization_config=bnb_config,
                        device_map="cuda",
                        low_cpu_mem_usage=True,
                    )
                    logger.info("Local LLM loaded successfully with 4-bit quantization on CUDA.")
                except Exception as e:
                    logger.warning(f"4-bit quantization load failed ({e}), loading with standard FP16...")
                    self.model = AutoModelForCausalLM.from_pretrained(
                        self.model_name,
                        device_map="cuda",
                        torch_dtype=torch.float16,
                        low_cpu_mem_usage=True,
                    )
            else:
                torch_dtype = torch.float16 if device.startswith("cuda") else torch.float32
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    device_map=device if device.startswith("cuda") else None,
                    torch_dtype=torch_dtype,
                    low_cpu_mem_usage=True,
                )

        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        logger.info(f"RAG engine initialized successfully with model {self.model_name}.")

    def _reset_empty_index(self) -> None:
        """Reset the vector store to a clean empty FAISS index."""
        d = getattr(self, "embedding_dimension", 384)
        index = faiss.IndexFlatL2(d)
        self.vector_store = FAISS(
            embedding_function=self.embedding_model,
            index=index,
            docstore=InMemoryDocstore({}),
            index_to_docstore_id={},
        )

    def _rebuild_index(self) -> None:
        """Deterministically rebuild FAISS index from remaining chunks_metadata."""
        logger.info(f"Rebuilding FAISS index for {len(self.chunks_metadata)} chunks")
        self._reset_empty_index()
        if self.chunks_metadata:
            texts = [m["content"] for m in self.chunks_metadata]
            ids = [m["id"] for m in self.chunks_metadata]
            self.vector_store.add_texts(texts, ids=ids)

    def _rebuild_bm25(self) -> None:
        """Rebuild and cache the BM25 index from current chunks_metadata."""
        if not self.chunks_metadata:
            self._bm25 = None
            return
        try:
            def tokenize(text: str) -> List[str]:
                return re.findall(r"\w+", text.lower())
            corpus = [tokenize(m["content"]) for m in self.chunks_metadata]
            self._bm25 = BM25Okapi(corpus)
        except Exception as e:
            logger.warning(f"BM25 cache rebuild failed: {e}")
            self._bm25 = None

    def _persist_state(self) -> None:
        """Persist FAISS index and chunk/file metadata atomically to disk."""
        try:
            self.persist_dir.mkdir(parents=True, exist_ok=True)
            index_path = self.persist_dir / "index.faiss"
            meta_path = self.persist_dir / "metadata.json"
            tmp_meta_path = self.persist_dir / "metadata.json.tmp"

            with self._lock:
                if self.vector_store is not None and self.vector_store.index is not None:
                    tmp_index_path = index_path.with_suffix(".faiss.tmp")
                    faiss.write_index(self.vector_store.index, str(tmp_index_path))
                    tmp_index_path.replace(index_path)

                index_to_docstore_id = {}
                if self.vector_store is not None:
                    index_to_docstore_id = {
                        str(k): v for k, v in self.vector_store.index_to_docstore_id.items()
                    }

                payload = {
                    "chunks_metadata": self.chunks_metadata,
                    "file_info": self.file_info,
                    "file_status": self.file_status,
                    "index_to_docstore_id": index_to_docstore_id,
                }
                with tmp_meta_path.open("w", encoding="utf-8") as f:
                    json.dump(payload, f, ensure_ascii=False)
                os.replace(tmp_meta_path, meta_path)

            logger.info(
                f"Persisted vector store ({len(self.file_info)} files, "
                f"{len(self.chunks_metadata)} chunks) to {self.persist_dir}"
            )
        except Exception as e:
            logger.error(f"Failed to persist vector store state: {e}", exc_info=True)

    def _load_persisted_state(self) -> None:
        """Reload persisted FAISS index and metadata from disk if available."""
        meta_path = self.persist_dir / "metadata.json"
        index_path = self.persist_dir / "index.faiss"
        if not meta_path.exists():
            return

        try:
            with meta_path.open("r", encoding="utf-8") as f:
                payload = json.load(f)

            self.chunks_metadata = payload.get("chunks_metadata", [])
            self.file_info = payload.get("file_info", {})
            self.file_status = payload.get("file_status", {})
            raw_i2d = payload.get("index_to_docstore_id", {})
            index_to_docstore_id = {int(k): v for k, v in raw_i2d.items()}

            if not self.chunks_metadata:
                self._reset_empty_index()
                return

            if index_path.exists():
                index = faiss.read_index(str(index_path))
                if index.ntotal == len(self.chunks_metadata) and len(index_to_docstore_id) == len(self.chunks_metadata):
                    docstore_dict = {
                        m["id"]: Document(
                            page_content=m["content"],
                            metadata={"id": m["id"], "file_id": m["file_id"]},
                        )
                        for m in self.chunks_metadata
                    }
                    self.vector_store = FAISS(
                        embedding_function=self.embedding_model,
                        index=index,
                        docstore=InMemoryDocstore(docstore_dict),
                        index_to_docstore_id=index_to_docstore_id,
                    )
                    logger.info(
                        f"Loaded persisted vector store ({len(self.file_info)} files, "
                        f"{len(self.chunks_metadata)} chunks) from {self.persist_dir}"
                    )
                    return

            # Fallback: deterministically rebuild FAISS index from persisted chunks
            self._rebuild_index()
            logger.info(
                f"Rebuilt vector store from persisted metadata ({len(self.file_info)} files, "
                f"{len(self.chunks_metadata)} chunks)"
            )
        except Exception as e:
            logger.error(f"Failed to load persisted vector store ({e}); starting clean.", exc_info=True)
            self.chunks_metadata = []
            self.file_info = {}
            self.file_status = {}
            self._reset_empty_index()

    @staticmethod
    def _detect_heading(line: str) -> Optional[str]:
        """
        Detect structural section boundaries across general document formats.
        Identifies:
        - Markdown headers (# H1, ## H2, etc.)
        - Page / slide markers (--- Page X ---, --- Slide X ---)
        - All-caps headings (EXPERIENCE, PROJECTS, CERTIFICATIONS, EDUCATION, etc.)
        - Numbered / lettered headers (1. Introduction, 2.1 Methodology, A. Appendix)
        - Markdown bold headers (**Header**, __Header__)
        """
        stripped = line.strip()
        if not stripped:
            return None

        # Never treat bullet lines or sub-descriptions as top-level section headers
        if stripped.startswith(("*", "-", "•", "◦", "▪", ">")):
            return None

        # 1. Page / Slide markers
        m_page = re.match(r"^---\s*(?:Page|Slide)\s*(\d+).*?---$", stripped, re.IGNORECASE)
        if m_page:
            return f"Page {m_page.group(1)}"

        # 2. Markdown headers (# Heading)
        m_md = re.match(r"^#{1,6}\s+(.+)$", stripped)
        if m_md:
            return m_md.group(1).strip()

        # 3. Bold/underlined standalone headers (**Section**, __Section__)
        m_bold = re.match(r"^(\*\*|__)(.+?)\1:?$", stripped)
        if m_bold:
            cand = m_bold.group(2).strip()
            if 2 <= len(cand) <= 70 and not cand.endswith((".", "?", "!", ",")):
                return cand

        # 4. Numbered / Lettered section headers (e.g., "1. Introduction", "2.1 Background", "A. Overview")
        m_num = re.match(r"^(?:\d+(?:\.\d+)*|[A-Z]\.)\s+([A-Za-z0-9\s,\-–—/&():]+)$", stripped)
        if m_num:
            cand = m_num.group(1).strip().rstrip(":")
            if 2 <= len(cand) <= 70 and not cand.endswith((".", "?", "!", ",")):
                return cand

        # 5. All-Caps structural headings (standalone OR followed by trailing dates/location on same line)
        # Examples: "EXPERIENCE", "PROJECTS", "EDUCATION  2021 - 2025", "EXPERIENCE  Chennai, India"
        clean = re.sub(r"[:\-_]+$", "", stripped).strip()
        if 2 <= len(clean) <= 60:
            letters = re.findall(r"[a-zA-Z]", clean)
            if letters and len(letters) >= 2 and all(c.isupper() for c in letters):
                if not stripped.endswith((".", "?", "!", ",")):
                    return clean

        # Leading all-caps section header with trailing date/location/range on same line
        m_caps_trailing = re.match(
            r"^([A-Z][A-Z\s&/]{2,35}?)\s+(?:\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b|[A-Z][a-z]+,\s*[A-Z]|[|–—\-])",
            stripped,
        )
        if m_caps_trailing:
            cand = m_caps_trailing.group(1).strip().rstrip(":")
            if 2 <= len(cand) <= 40:
                return cand

        # 6. Title-Case standalone section headers (e.g. "Education", "Experience", "Projects", "Technical Skills", "Certifications")
        known_section_titles = {
            "education",
            "experience",
            "work experience",
            "projects",
            "technical skills",
            "skills",
            "competitive programming",
            "achievements",
            "certifications",
            "internships",
            "publications",
            "awards",
            "summary",
            "objective",
        }
        title_cand = re.sub(r"[:\-_]+$", "", stripped).strip()
        if title_cand.lower() in known_section_titles:
            return title_cand

        return None

    def _chunk_document_structure_aware(
        self, text: str, filename: str, file_id: str
    ) -> List[Dict[str, Any]]:
        """
        Structure-aware chunking:
        - Detects section boundaries and page markers.
        - NEVER merges text across major top-level sections into the same chunk.
        - Sub-splits large sections using RecursiveCharacterTextSplitter strictly within that section.
        - Prepend structural metadata:
          [Document: <filename> | Page: <page_num> | Section: <detected_heading>]
        """
        # Normalize inline all-caps section headers onto standalone lines before splitting
        section_keywords = (
            "WORK EXPERIENCE",
            "TECHNICAL SKILLS",
            "COMPETITIVE PROGRAMMING",
            "EDUCATION",
            "EXPERIENCE",
            "PROJECTS",
            "SKILLS",
            "ACHIEVEMENTS",
            "CERTIFICATIONS",
            "INTERNSHIPS",
            "PUBLICATIONS",
            "AWARDS",
            "SUMMARY",
            "OBJECTIVE",
        )
        pattern_str = "|".join(re.escape(k) for k in section_keywords)
        text = re.sub(rf"(?<=\S)[ \t]+({pattern_str})(?=\s|$|:)", r"\n\1", text)
        text = re.sub(
            rf"(?m)^[ \t]*({pattern_str})[ \t]*:?[ \t]+(?=[A-Z][a-z]|[•\-\*])",
            r"\1\n",
            text,
        )

        lines = text.splitlines()
        sections: List[Dict[str, Any]] = []
        current_page = 1
        current_heading = "Overview"
        current_lines: List[str] = []

        for line in lines:
            stripped = line.strip()
            # Detect page/slide change
            m_page = re.match(r"^---\s*(?:Page|Slide)\s*(\d+).*?---$", stripped, re.IGNORECASE)
            if m_page:
                current_page = int(m_page.group(1))
                continue

            h = self._detect_heading(line)
            if h:
                if current_lines and any(l.strip() for l in current_lines):
                    sections.append({
                        "heading": current_heading,
                        "page": current_page,
                        "text": "\n".join(current_lines).strip()
                    })
                    current_lines = []
                current_heading = h
            else:
                current_lines.append(line)

        if current_lines and any(l.strip() for l in current_lines):
            sections.append({
                "heading": current_heading,
                "page": current_page,
                "text": "\n".join(current_lines).strip()
            })

        # Fallback if no sections identified
        if not sections and text.strip():
            sections.append({
                "heading": "General",
                "page": 1,
                "text": text.strip()
            })

        chunks: List[Dict[str, Any]] = []
        chunk_idx = 0

        for sec in sections:
            sec_heading = sec["heading"]
            sec_page = sec["page"]
            sec_text = sec["text"]

            if not sec_text:
                continue

            # Split only within this section to prevent cross-section bleed
            if len(sec_text) > settings.CHUNK_SIZE:
                sub_chunks = self.text_splitter.split_text(sec_text)
            else:
                sub_chunks = [sec_text]

            for sub in sub_chunks:
                if not sub.strip():
                    continue
                header_prefix = f"[Document: {filename} | Page: {sec_page} | Section: {sec_heading}]\n"
                chunk_content = header_prefix + sub.strip()
                chunk_id = f"{file_id}_{chunk_idx}"
                chunks.append({
                    "id": chunk_id,
                    "file_id": file_id,
                    "filename": filename,
                    "file_name": filename,
                    "chunk_index": chunk_idx,
                    "content": chunk_content,
                    "raw_content": sub.strip(),
                    "snippet": sub.strip()[:200] + "..." if len(sub.strip()) > 200 else sub.strip(),
                    "section": sec_heading,
                    "page_number": sec_page,
                    "page": sec_page,
                })
                chunk_idx += 1

        return chunks

    def add_document(self, text: str, file_id: str, filename: str) -> int:
        """
        Structure-aware chunk, embed, and add to vector store.
        Tracks token and character counts per document.
        Returns the number of chunks created.
        """
        char_count = len(text)
        token_count = (
            len(self.tokenizer.encode(text, add_special_tokens=False))
            if self.tokenizer
            else max(1, len(text.split()) * 4 // 3)
        )

        chunks = self._chunk_document_structure_aware(text, filename, file_id)
        logger.info(
            f"File {filename}: {len(chunks)} structure-aware chunks created "
            f"(tokens: {token_count}, chars: {char_count})"
        )

        if not chunks:
            return 0

        with self._lock:
            # Add to vector store
            texts = [c["content"] for c in chunks]
            ids = [c["id"] for c in chunks]
            self.vector_store.add_texts(texts, ids=ids)

            # Store metadata
            for c in chunks:
                self.chunks_metadata.append(c)

            # Track file info with token and character counts
            self.file_info[file_id] = {
                "filename": filename,
                "chunk_count": len(chunks),
                "status": "completed",
                "token_count": token_count,
                "char_count": char_count,
            }
            self.file_status[file_id] = "completed"

            # Rebuild BM25 cache
            self._rebuild_bm25()

        self._persist_state()

        return len(chunks)

    def delete_document(self, file_id: str) -> bool:
        """Remove all chunks for a given file_id cleanly from the vector store."""
        chunks_to_remove = [m for m in self.chunks_metadata if m["file_id"] == file_id]
        chunk_ids = [m["id"] for m in chunks_to_remove]

        if not chunks_to_remove and file_id not in self.file_info:
            return False

        with self._lock:
            if chunk_ids and self.vector_store is not None:
                try:
                    self.vector_store.delete(chunk_ids)
                except Exception as e:
                    logger.warning(f"vector_store.delete failed ({e}), will rebuild index")

            self.chunks_metadata = [
                m for m in self.chunks_metadata if m["file_id"] != file_id
            ]

            if file_id in self.file_info:
                del self.file_info[file_id]
            if file_id in self.file_status:
                del self.file_status[file_id]

            # Reset or rebuild FAISS index cleanly to guarantee zero stale vectors
            if not self.chunks_metadata:
                self._reset_empty_index()
            else:
                if self.vector_store.index.ntotal != len(self.chunks_metadata):
                    self._rebuild_index()

            # Rebuild BM25 cache
            self._rebuild_bm25()

        self._persist_state()
        return True

    def _retrieve_context(
        self, question: str, file_ids: Optional[List[str]] = None
    ) -> Tuple[List[str], List[Dict[str, Any]], str]:
        """
        Retrieves context using:
        1. Short-document full-context bypass (<= 2500 tokens / 10000 chars)
        2. Intent-aware hybrid retrieval (dense FAISS + BM25 + keyword boost + doc order)
        Returns structured citations with file_name, page, section, and snippet.
        """
        if not self.chunks_metadata:
            return [], [], "no_documents"

        # Determine active files in scope
        active_files = (
            [fid for fid in file_ids if fid in self.file_info]
            if file_ids
            else list(self.file_info.keys())
        )
        if not active_files:
            return [], [], "no_documents"

        # Filter candidate chunks to active files
        candidate_chunks = [
            m for m in self.chunks_metadata if m["file_id"] in active_files
        ]
        if not candidate_chunks:
            return [], [], "no_documents"

        intent = self._detect_intent(question)

        # Check total tokens & characters across active files for short-document bypass
        total_tokens = sum(
            self.file_info[fid].get("token_count", 0) for fid in active_files
        )
        total_chars = sum(
            self.file_info[fid].get("char_count", 0) for fid in active_files
        )

        is_short_doc = (total_tokens <= 2500) or (total_chars <= 10000)

        # ---------------------------------------------------------
        # 1. Short-Document Full-Context Bypass
        # ---------------------------------------------------------
        if is_short_doc:
            logger.info(
                f"Short-document full context bypass active (tokens: {total_tokens}, chars: {total_chars}). "
                f"Passing all {len(candidate_chunks)} ordered chunks directly."
            )
            ordered_chunks = sorted(
                candidate_chunks, key=lambda m: (m["file_id"], m["chunk_index"])
            )
            context_chunks = [m["content"] for m in ordered_chunks]
            sources = []
            for m in ordered_chunks:
                snippet = (
                    m["raw_content"][:200] + "..."
                    if len(m["raw_content"]) > 200
                    else m["raw_content"]
                )
                sources.append({
                    "file_id": m["file_id"],
                    "filename": m.get("filename", "Unknown"),
                    "file_name": m.get("filename", "Unknown"),
                    "page_number": m.get("page_number", 1),
                    "page": m.get("page_number", 1),
                    "section": m.get("section", "General"),
                    "content_snippet": snippet,
                    "snippet": snippet,
                    "relevance_score": 1.0,
                })
            return context_chunks, sources, intent

        # ---------------------------------------------------------
        # 2. Intent-Aware Hybrid Retrieval (> 2500 tokens)
        # ---------------------------------------------------------
        is_exhaustive = (intent in ("request_exhaustive", "request_summary")) or any(
            phrase in question.lower()
            for phrase in [
                "list all", "list every", "all projects", "all skills",
                "all certifications", "all jobs", "name all", "show all",
                "give all", "tell me all", "what are all", "all the",
                "every", "summarize", "overview", "compare", "entire"
            ]
        )

        top_k = min(len(candidate_chunks), 12 if is_exhaustive else settings.TOP_K_RESULTS)

        # Dense retrieval from FAISS
        dense_scores: Dict[str, float] = {}
        try:
            search_k = min(len(candidate_chunks), max(top_k * 3, 20))
            docs_with_scores = self.vector_store.similarity_search_with_score(
                question, k=search_k
            )
            for doc, score in docs_with_scores:
                meta = next(
                    (m for m in candidate_chunks if m["content"] == doc.page_content), None
                )
                if meta:
                    sim = 1.0 / (1.0 + float(score))
                    dense_scores[meta["id"]] = sim
        except Exception as e:
            logger.warning(f"Dense vector similarity search failed: {e}")

        # BM25 Lexical scoring
        bm25_scores: Dict[str, float] = {}
        try:
            def tokenize(text: str) -> List[str]:
                return re.findall(r"\w+", text.lower())

            # Use cached BM25 if available and covers all candidate chunks;
            # fall back to rebuilding against candidate_chunks only when needed.
            if self._bm25 is not None and len(self.chunks_metadata) == len(candidate_chunks):
                bm25 = self._bm25
                chunk_list = candidate_chunks
            else:
                corpus = [tokenize(m["content"]) for m in candidate_chunks]
                bm25 = BM25Okapi(corpus)
                chunk_list = candidate_chunks

            raw_scores = bm25.get_scores(tokenize(question))
            max_s = max(raw_scores) if len(raw_scores) > 0 else 0.0
            min_s = min(raw_scores) if len(raw_scores) > 0 else 0.0
            for i, meta in enumerate(chunk_list):
                if max_s > min_s:
                    norm = float((raw_scores[i] - min_s) / (max_s - min_s))
                else:
                    norm = 0.5 if raw_scores[i] > 0 else 0.0
                bm25_scores[meta["id"]] = norm
        except Exception as e:
            logger.warning(f"BM25 scoring failed: {e}")

        # Combine Dense (0.6) + BM25 (0.4) + Keyword Match Boost
        query_words = set(re.findall(r"\b[A-Za-z0-9]{3,}\b", question.lower()))
        hybrid_ranked: List[Tuple[float, Dict[str, Any]]] = []

        for m in candidate_chunks:
            cid = m["id"]
            d_score = dense_scores.get(cid, 0.0)
            b_score = bm25_scores.get(cid, 0.0)
            base_score = 0.6 * d_score + 0.4 * b_score

            content_lower = m["content"].lower()
            keyword_matches = sum(1 for w in query_words if w in content_lower)
            boost = (keyword_matches / len(query_words)) * 0.15 if query_words else 0.0

            final_score = base_score + boost
            hybrid_ranked.append((final_score, m))

        # Sort by hybrid score descending and pick top_k
        hybrid_ranked.sort(key=lambda x: x[0], reverse=True)
        selected_pairs = hybrid_ranked[:top_k]

        # Order by document appearance (file_id, chunk_index)
        if is_exhaustive:
            selected_pairs.sort(key=lambda x: (x[1]["file_id"], x[1]["chunk_index"]))

        context_chunks = [pair[1]["content"] for pair in selected_pairs]
        sources = []
        for score, m in selected_pairs:
            snippet = (
                m["raw_content"][:200] + "..."
                if len(m["raw_content"]) > 200
                else m["raw_content"]
            )
            sources.append({
                "file_id": m["file_id"],
                "filename": m.get("filename", "Unknown"),
                "file_name": m.get("filename", "Unknown"),
                "page_number": m.get("page_number", 1),
                "page": m.get("page_number", 1),
                "section": m.get("section", "General"),
                "content_snippet": snippet,
                "snippet": snippet,
                "relevance_score": round(min(1.0, max(0.0, score)), 4),
            })

        return context_chunks, sources, intent

    def query(
        self,
        question: str,
        file_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Retrieve relevant chunks, detect intent, and generate a response.
        This is a synchronous method — call via asyncio.to_thread().

        Returns:
            Dict with keys: answer, sources, intent
        """
        if not self.chunks_metadata:
            return {
                "answer": "The provided notes do not contain information to answer this question.",
                "sources": [],
                "intent": "no_documents",
            }

        context_chunks, sources, intent = self._retrieve_context(question, file_ids)
        if not context_chunks:
            return {
                "answer": "The provided notes do not contain information to answer this question.",
                "sources": [],
                "intent": intent,
            }

        # Build prompt & messages
        messages, prompt = self._build_prompt_messages(context_chunks, question, intent)

        # Generate answer
        answer = self._generate_from_messages(messages, prompt)

        return {
            "answer": answer,
            "sources": sources,
            "intent": intent,
        }

    async def query_stream(
        self,
        question: str,
        file_ids: Optional[List[str]] = None,
        pre_retrieved: Optional[Tuple[List[Dict[str, Any]], List[Dict[str, Any]], str]] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Streaming version of query. Yields tokens as they are generated.
        Uses asyncio.to_thread for retrieval, then streams generation.
        """
        if not self.chunks_metadata:
            yield "The provided notes do not contain information to answer this question."
            return

        if pre_retrieved is not None:
            context_chunks, sources, intent = pre_retrieved
        else:
            context_chunks, sources, intent = await asyncio.to_thread(
                self._retrieve_context, question, file_ids
            )
        if not context_chunks:
            yield "The provided notes do not contain information to answer this question."
            return

        messages, prompt = self._build_prompt_messages(context_chunks, question, intent)

        if self.use_hf_api and self.hf_client:
            try:
                stream = self.hf_client.chat_completion(
                    messages=messages,
                    max_tokens=settings.MAX_NEW_TOKENS,
                    temperature=settings.TEMPERATURE,
                    top_p=0.9,
                    stream=True,
                )
                for chunk in stream:
                    delta = chunk.choices[0].delta.content or ""
                    if delta:
                        yield delta
                return
            except Exception as e:
                logger.warning(f"HF API stream failed ({e}), falling back to local generation...")

        # Local streaming using TextIteratorStreamer
        if self.model is not None and self.tokenizer is not None:
            if hasattr(self.tokenizer, "apply_chat_template") and getattr(
                self.tokenizer, "chat_template", None
            ):
                formatted_prompt = self.tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
            else:
                formatted_prompt = prompt

            inputs = self.tokenizer(formatted_prompt, return_tensors="pt").to(self.model.device)
            streamer = TextIteratorStreamer(
                self.tokenizer, skip_prompt=True, skip_special_tokens=True
            )
            max_gen_tokens = min(getattr(settings, "MAX_NEW_TOKENS", 384), 384)
            use_sample = settings.TEMPERATURE > 0.1
            gen_kwargs = dict(
                **inputs,
                streamer=streamer,
                max_new_tokens=max_gen_tokens,
                do_sample=use_sample,
                repetition_penalty=1.08,
                pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id,
                eos_token_id=self._get_stop_token_ids(),
            )
            if use_sample:
                gen_kwargs["temperature"] = settings.TEMPERATURE

            thread = threading.Thread(target=self.model.generate, kwargs=gen_kwargs)
            thread.daemon = True
            thread.start()

            for new_text in streamer:
                if new_text:
                    cleaned_tok = (
                        new_text.replace("<|im_end|>", "")
                        .replace("<|endoftext|>", "")
                    )
                    if cleaned_tok:
                        yield cleaned_tok
                        await asyncio.sleep(0.005)
            await asyncio.to_thread(thread.join)
        else:
            # Fallback simple generation
            full_response = await asyncio.to_thread(
                self._generate_from_messages, messages, prompt
            )
            words = full_response.split(" ")
            for i, word in enumerate(words):
                separator = " " if i > 0 else ""
                yield separator + word
                await asyncio.sleep(0.02)

    @staticmethod
    def _detect_intent(query: str) -> str:
        """Detect intent including exhaustive listings, summaries, quizzes, or Q&A."""
        query_lower = query.lower()
        if any(
            kw in query_lower
            for kw in (
                "list all", "list every", "all projects", "all skills",
                "all certifications", "all jobs", "name all", "show all",
                "give all", "tell me all", "what are all", "all the",
                "every project", "every skill", "exhaustive", "full list",
                "list the projects", "projects name"
            )
        ):
            return "request_exhaustive"
        if any(kw in query_lower for kw in ("summarize", "summary", "tl;dr", "overview", "brief")):
            return "request_summary"
        if any(kw in query_lower for kw in ("quiz", "test me", "flashcard", "practice question")):
            return "request_quiz"
        return "ask_question"

    def _build_prompt_messages(
        self, context: List[str], query: str, intent: str
    ) -> Tuple[List[Dict[str, str]], str]:
        """
        Builds the strict grounded prompt and message list.
        Preserves all [Document | Page | Section] headers in context chunks.
        Supports 8,192+ token context budget (never truncates 2,500 token documents).
        """
        # Context window budget (align with 8k+ model window)
        model_max = getattr(self.tokenizer, "model_max_length", 8192) if self.tokenizer else 8192
        if model_max > 32768 or model_max <= 0:
            model_max = 8192

        # Budget of at least 4,000 tokens for context ensures 2,500-token documents are never truncated
        safe_budget = max(4000, model_max - settings.MAX_NEW_TOKENS - 500)

        context_chunks = []
        current_tokens = 0
        for chunk in context:
            chunk_tokens = (
                len(self.tokenizer.encode(chunk, add_special_tokens=False))
                if self.tokenizer
                else len(chunk) // 4
            )
            if current_tokens + chunk_tokens < safe_budget:
                context_chunks.append(chunk)
                current_tokens += chunk_tokens
            else:
                logger.warning(
                    f"Context budget reached ({current_tokens}/{safe_budget} tokens). "
                    f"Used {len(context_chunks)}/{len(context)} chunks."
                )
                break

        context_text = "\n\n".join(context_chunks)

        system_prompt = (
            "You are an accurate, strictly grounded study partner and factual analyst.\n"
            "Your answers must be based SOLELY on the provided context below. Do not use outside knowledge, speculate, or make assumptions.\n\n"
            "CRITICAL GROUNDING RULES:\n"
            "1. ENTITY ISOLATION: Attribute skills, responsibilities, tools, and achievements strictly to the exact entity, company, or section where they are explicitly stated in the context. Never attribute technologies, tools, or bullet points from one project/company to another. When asked about a specific entity or work item, explicitly state its section or role from the context if shown.\n"
            "2. FAITHFUL RELATIONSHIPS: Preserve exact subject-action-object relationships as written in the source text. Never invert who performed an action (who built something vs. who uses it — for example, if an owner uses a phone to manage stock, do NOT state that a system or company was built from a phone).\n"
            "3. OBJECTIVE TONE: Output only direct, factual answers. Do not add third-person editorializing, praise, flowery commentary, or conversational filler (e.g. do not say 'Impressive work!', 'The candidate is skilled', or 'In conclusion'). Stop immediately once the answer is complete.\n"
            "4. CLEAN REFUSAL RULE: If and ONLY IF the requested information is not mentioned anywhere in the provided context, respond with exactly:\n"
            "\"The provided notes do not contain information to answer this question.\"\n"
            "Do NOT fabricate, guess, or infer missing details. NEVER append a refusal sentence, disclaimer, or contradictory text if you are already providing an answer from the context.\n"
            "5. SECTION-SCOPED LISTS: When asked to list items under a specific section (e.g., projects, certifications, skills), output ONLY the item titles/names under that section—never include bullet-point descriptions or items from other sections such as Certifications or Experience."
        )

        user_content = f"Context:\n{context_text}\n\nQuestion: {query}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        if hasattr(self.tokenizer, "apply_chat_template") and getattr(
            self.tokenizer, "chat_template", None
        ):
            prompt = self.tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
        else:
            prompt = f"{system_prompt}\n\n{user_content}\n\nAnswer:"

        return messages, prompt

    def _get_stop_token_ids(self) -> List[int]:
        """Collect all valid EOS / ChatML stop token IDs for the active tokenizer."""
        stop_ids: List[int] = []
        if self.tokenizer is None:
            return stop_ids
        unk_id = getattr(self.tokenizer, "unk_token_id", None)
        eos_id = getattr(self.tokenizer, "eos_token_id", None)
        if eos_id is not None and eos_id != unk_id:
            stop_ids.append(eos_id)
        try:
            for tok in ("<|im_end|>", "<|endoftext|>"):
                tok_id = self.tokenizer.convert_tokens_to_ids(tok)
                if tok_id is not None and tok_id != unk_id and tok_id not in stop_ids:
                    stop_ids.append(tok_id)
        except Exception:
            pass
        return stop_ids

    @staticmethod
    def _clean_generated_text(text: str, hit_max_tokens: bool = False) -> str:
        """Strip trailing ChatML/EOS artifacts and incomplete sentence fragments if truncated."""
        cleaned = re.sub(r"(<\|im_end\|>|<\|endoftext\|>)+.*$", "", text, flags=re.DOTALL).strip()
        if hit_max_tokens and cleaned and not cleaned.endswith((".", "!", "?", "\n")):
            last_end = max(cleaned.rfind("."), cleaned.rfind("!"), cleaned.rfind("?"), cleaned.rfind("\n"))
            if last_end > len(cleaned) // 3:
                cleaned = cleaned[: last_end + 1].strip()
        return cleaned

    def _generate_from_messages(self, messages: List[Dict[str, str]], prompt: str) -> str:
        """Generate response from chat messages using HF Inference API or local model."""
        if self.use_hf_api and self.hf_client:
            try:
                res = self.hf_client.chat_completion(
                    messages=messages,
                    max_tokens=settings.MAX_NEW_TOKENS,
                    temperature=settings.TEMPERATURE,
                    top_p=0.9,
                )
                return self._clean_generated_text(res.choices[0].message.content)
            except Exception as e:
                logger.warning(f"HF API chat_completion failed ({e}), falling back to local model")

        # Local model generation
        if self.model is not None and self.tokenizer is not None:
            if hasattr(self.tokenizer, "apply_chat_template") and getattr(
                self.tokenizer, "chat_template", None
            ):
                formatted_prompt = self.tokenizer.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
            else:
                formatted_prompt = prompt

            inputs = self.tokenizer(formatted_prompt, return_tensors="pt").to(self.model.device)
            max_gen_tokens = min(getattr(settings, "MAX_NEW_TOKENS", 384), 384)
            use_sample = settings.TEMPERATURE > 0.1
            gen_kwargs = dict(
                **inputs,
                max_new_tokens=max_gen_tokens,
                do_sample=use_sample,
                repetition_penalty=1.08,
                pad_token_id=self.tokenizer.pad_token_id or self.tokenizer.eos_token_id,
                eos_token_id=self._get_stop_token_ids(),
            )
            if use_sample:
                gen_kwargs["temperature"] = settings.TEMPERATURE

            with torch.no_grad():
                outputs = self.model.generate(**gen_kwargs)
            generated_tokens = outputs[0][inputs.input_ids.shape[1]:]
            hit_max = len(generated_tokens) >= max_gen_tokens
            decoded = self.tokenizer.decode(generated_tokens, skip_special_tokens=True)
            return self._clean_generated_text(decoded, hit_max_tokens=hit_max)

        return "The provided notes do not contain information to answer this question."

    @property
    def total_chunks(self) -> int:
        return len(self.chunks_metadata)

    @property
    def total_documents(self) -> int:
        return len(self.file_info)
