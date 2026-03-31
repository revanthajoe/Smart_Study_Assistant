"""
RAG Engine service.
Handles embeddings, vector storage, intent detection, and LLM generation.
All CPU-bound operations are designed to be called via asyncio.to_thread().
"""

import logging
import uuid
import asyncio
from typing import List, Dict, Any, Optional, AsyncGenerator

import numpy as np
import torch
import faiss
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.docstore.in_memory import InMemoryDocstore
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM

from app.config import settings

logger = logging.getLogger(__name__)

# Suppress tokenizer parallelism warnings
import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"


class RAGEngine:
    """
    Encapsulates the entire RAG pipeline: embeddings, vector store,
    intent detection, and LLM generation.
    """

    def __init__(self):
        self.vector_store: Optional[FAISS] = None
        self.embedding_model = None
        self.llm_generator = None
        self.tokenizer = None
        self.model_name: str = ""

        # Document tracking
        self.chunks_metadata: List[Dict[str, Any]] = []
        self.file_status: Dict[str, str] = {}
        self.file_info: Dict[str, Dict[str, Any]] = {}  # file_id -> {filename, chunk_count, status}

        # Text splitter config
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
        )

    def initialize(self) -> None:
        """Initialize embedding model, vector store, and LLM. Call once on startup."""
        logger.info("Initializing RAG engine...")

        # Load embedding model
        self.embedding_model = HuggingFaceEmbeddings(
            model_name=settings.EMBEDDING_MODEL
        )

        # Auto-detect embedding dimension from the model
        sample_embedding = self.embedding_model.embed_query("test")
        d = len(sample_embedding)
        logger.info(f"Detected embedding dimension: {d}")

        # Initialize empty FAISS index
        index = faiss.IndexFlatL2(d)
        docstore = InMemoryDocstore({})
        index_to_docstore_id = {}
        self.vector_store = FAISS(
            embedding_function=self.embedding_model,
            index=index,
            docstore=docstore,
            index_to_docstore_id=index_to_docstore_id,
        )

        # Load LLM
        device = settings.DEVICE
        logger.info(f"Using device for LLM: {device}")

        self.model_name = settings.LLM_MODEL
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                device_map=device,
                dtype=torch.float32,
                low_cpu_mem_usage=True,
            )
        except Exception as e:
            logger.error(f"Error loading primary model: {e}")
            self.model_name = settings.FALLBACK_LLM_MODEL
            logger.info(f"Falling back to {self.model_name}")
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            model = AutoModelForCausalLM.from_pretrained(self.model_name)

        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        self.llm_generator = pipeline(
            "text-generation",
            model=model,
            tokenizer=self.tokenizer,
            max_new_tokens=settings.MAX_NEW_TOKENS,
        )

        logger.info("RAG engine initialized successfully.")

    def add_document(self, text: str, file_id: str, filename: str) -> int:
        """
        Chunk text, embed, and add to vector store.
        Returns the number of chunks created.
        """
        chunks = self.text_splitter.split_text(text)
        logger.info(f"File {filename}: {len(chunks)} chunks created")

        if not chunks:
            return 0

        # Add to vector store
        ids = [f"{file_id}_{i}" for i in range(len(chunks))]
        self.vector_store.add_texts(chunks, ids=ids)

        # Store metadata
        for i, chunk in enumerate(chunks):
            self.chunks_metadata.append({
                "id": ids[i],
                "file_id": file_id,
                "filename": filename,
                "chunk_index": i,
                "content": chunk,
            })

        # Track file info
        self.file_info[file_id] = {
            "filename": filename,
            "chunk_count": len(chunks),
            "status": "completed",
        }

        return len(chunks)

    def delete_document(self, file_id: str) -> bool:
        """Remove all chunks for a given file_id from the vector store."""
        chunks_to_remove = [m for m in self.chunks_metadata if m["file_id"] == file_id]
        chunk_ids = [m["id"] for m in chunks_to_remove]

        if chunk_ids:
            self.vector_store.delete(chunk_ids)

        self.chunks_metadata = [
            m for m in self.chunks_metadata if m["file_id"] != file_id
        ]

        if file_id in self.file_info:
            del self.file_info[file_id]
        if file_id in self.file_status:
            del self.file_status[file_id]

        return True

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
                "answer": "No documents have been uploaded yet. Please upload some documents first.",
                "sources": [],
                "intent": "no_documents",
            }

        # Retrieve relevant chunks
        retrieved_docs = self.vector_store.similarity_search(
            question, k=settings.TOP_K_RESULTS
        )
        context_chunks = [doc.page_content for doc in retrieved_docs]

        # Detect intent
        intent = self._detect_intent(question)

        # Generate answer
        answer = self._generate_content(context_chunks, question, intent)

        # Build sources
        sources = []
        for doc in retrieved_docs:
            metadata = next(
                (m for m in self.chunks_metadata if m["content"] == doc.page_content),
                None,
            )
            if metadata:
                sources.append({
                    "file_id": metadata["file_id"],
                    "filename": metadata.get("filename", "Unknown"),
                    "page_number": None,
                    "content_snippet": (
                        doc.page_content[:200] + "..."
                        if len(doc.page_content) > 200
                        else doc.page_content
                    ),
                    "relevance_score": doc.metadata.get("score", 0.0)
                    if hasattr(doc, "metadata")
                    else 0.0,
                })

        return {
            "answer": answer,
            "sources": sources,
            "intent": intent,
        }

    async def query_stream(
        self,
        question: str,
        file_ids: Optional[List[str]] = None,
    ) -> AsyncGenerator[str, None]:
        """
        Streaming version of query. Yields tokens as they are generated.
        Uses asyncio.to_thread for CPU-bound retrieval, then streams generation.
        """
        if not self.chunks_metadata:
            yield "No documents have been uploaded yet. Please upload some documents first."
            return

        # Retrieve context (CPU-bound)
        retrieved_docs = await asyncio.to_thread(
            self.vector_store.similarity_search, question, k=settings.TOP_K_RESULTS
        )
        context_chunks = [doc.page_content for doc in retrieved_docs]

        intent = self._detect_intent(question)
        prompt = self._build_prompt(context_chunks, question, intent)

        # Generate with streaming simulation
        # (HuggingFace pipeline doesn't natively support async streaming,
        #  so we generate full response then yield in chunks)
        full_response = await asyncio.to_thread(
            self._generate_from_prompt, prompt
        )

        # Yield in word-sized chunks for smooth streaming
        words = full_response.split(" ")
        for i, word in enumerate(words):
            separator = " " if i > 0 else ""
            yield separator + word
            await asyncio.sleep(0.03)  # Small delay for streaming effect

    @staticmethod
    def _detect_intent(query: str) -> str:
        """Simple rule-based intent detection."""
        query_lower = query.lower()
        if any(kw in query_lower for kw in ("summarize", "summary", "tl;dr")):
            return "request_summary"
        if any(kw in query_lower for kw in ("quiz", "test me", "flashcard", "practice question")):
            return "request_quiz"
        return "ask_question"

    def _build_prompt(
        self, context: List[str], query: str, intent: str
    ) -> str:
        """Build the chat prompt based on intent."""
        # Determine token budget dynamically to prevent IndexError overflows
        model_max = getattr(self.tokenizer, "model_max_length", 1024)
        # Cap out-of-bounds meta configs (some tokenizers default to infinitely large int)
        if model_max > 8192:
            model_max = 2048
            
        # Reserve minimum safe threshold for prompt template boundaries and the generation max
        safe_budget = max(100, model_max - settings.MAX_NEW_TOKENS - 200)

        # Interactively construct context string safely under token limits
        context_chunks = []
        current_tokens = 0
        for chunk in context:
            # Estimate chunk length
            chunk_tokens = len(self.tokenizer.encode(chunk, add_special_tokens=False))
            if current_tokens + chunk_tokens < safe_budget:
                context_chunks.append(chunk)
                current_tokens += chunk_tokens
            else:
                logger.warning(f"Context truncated to fit model limit. Used {len(context_chunks)}/{len(context)} chunks. Token estimation: {current_tokens}/{safe_budget}")
                break
                
        context_text = "\n".join(context_chunks)

        prompts = {
            "ask_question": {
                "system": (
                    "You are a knowledgeable and friendly study partner. "
                    "Explain the answer to the following question in a clear, elaborate, and natural-sounding way, "
                    "based ONLY on the provided context. Provide code (program) if it is a programming concept else not required. "
                    "If the context does not contain the information, state that you cannot answer from the provided notes."
                ),
                "user": f"Context:\n{context_text}\n\nQuestion: {query}",
            },
            "request_summary": {
                "system": (
                    "You are a friendly and engaging study partner. "
                    "Create a concise, easy-to-read summary of the key points from the following context. "
                    "Use bullet points and markdown formatting."
                ),
                "user": f"Context:\n{context_text}\n\nSummary:",
            },
            "request_quiz": {
                "system": (
                    "You are a friendly and engaging study partner. "
                    "Create an engaging multiple-choice quiz with 3 to 4 questions based on the following context. "
                    "For each question, provide four options (A, B, C, D), and clearly state the correct answer."
                ),
                "user": f"Context:\n{context_text}\n\nQuiz:",
            },
        }

        prompt_pair = prompts.get(intent, prompts["ask_question"])
        messages = [
            {"role": "system", "content": prompt_pair["system"]},
            {"role": "user", "content": prompt_pair["user"]},
        ]

        # Use chat template if tokenizer supports it, otherwise fall back to plain text
        if getattr(self.tokenizer, "chat_template", None):
            return self.tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )

        # Plain-text fallback for models without chat templates (e.g. GPT-2)
        return f"{prompt_pair['system']}\n\n{prompt_pair['user']}\n\nAnswer:"

    def _generate_from_prompt(self, prompt: str) -> str:
        """Generate response from a formatted prompt."""
        response = self.llm_generator(prompt)
        full_response_text = response[0]["generated_text"]
        answer = full_response_text[len(prompt):].strip()
        return answer

    def _generate_content(
        self, context: List[str], query: str, intent: str
    ) -> str:
        """Generates response based on intent."""
        prompt = self._build_prompt(context, query, intent)
        return self._generate_from_prompt(prompt)

    @property
    def total_chunks(self) -> int:
        return len(self.chunks_metadata)

    @property
    def total_documents(self) -> int:
        return len(self.file_info)
