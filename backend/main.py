from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import uuid
import time
from typing import List, Optional, Dict, Any
from contextlib import asynccontextmanager
import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.docstore.in_memory import InMemoryDocstore
from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
import torch
from pypdf import PdfReader
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
from pdf2image import convert_from_path
import cv2
import faiss

# Suppress warnings
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the RAG system on startup."""
    global vector_store, embedding_model, llm_generator, tokenizer

    print("Initializing RAG system...")

    # Load embedding model
    embedding_model = SentenceTransformerEmbeddings(model_name='BAAI/bge-large-en-v1.5')

    # Initialize empty FAISS index with proper docstore
    d = 1024  # Dimension for bge-large-en-v1.5
    index = faiss.IndexFlatL2(d)
    docstore = InMemoryDocstore({})
    index_to_docstore_id = {}
    vector_store = FAISS(embedding_model.embed_query, index, docstore, index_to_docstore_id)

    # Load Llama model
    # Use CPU for LLM to avoid MPS compatibility issues with matrix operations
    device = "cpu"
    print(f"Using device for LLM: {device}")

    model_name = "meta-llama/Llama-3.2-3B-Instruct"
    
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name, token=HF_TOKEN)
        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            device_map=device,
            dtype=torch.float32,  # Use float32 for better CPU compatibility
            token=HF_TOKEN,
            low_cpu_mem_usage=True  # Optimize for CPU usage
        )
    except Exception as e:
        print(f"Error loading model: {e}")
        # Fallback to a smaller model if the main one fails
        model_name = "microsoft/DialoGPT-medium"
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForCausalLM.from_pretrained(model_name)
        print(f"Fallback to {model_name}")

    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    llm_generator = pipeline(
        "text-generation",
        model=model,
        tokenizer=tokenizer,
        max_new_tokens=1024
    )

    print("RAG system initialized successfully.")
    yield
    # Cleanup code here if needed

app = FastAPI(title="Study Notes Q&A Backend", version="1.0.0", lifespan=lifespan)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080", "http://localhost:8081"],  # Added 8081
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global variables for the RAG system
vector_store = None
embedding_model = None
llm_generator = None
tokenizer = None
chunks_metadata = []  # List of dicts with chunk info and file_id
file_status = {}  # file_id -> status

HF_TOKEN = os.getenv("HF_TOKEN", "")  # Set your token here or use env var

class QueryRequest(BaseModel):
    question: str
    file_ids: Optional[List[str]] = None

class QueryResponse(BaseModel):
    answer: str
    sources: List[Dict[str, Any]]
    metadata: Dict[str, Any]

class UploadResponse(BaseModel):
    success: bool
    file_id: str
    message: str

class StatusResponse(BaseModel):
    status: str
    progress: Optional[float] = None

def advanced_preprocess_for_ocr(image):
    """Applies advanced preprocessing to a PIL image for OCR."""
    open_cv_image = np.array(image.convert('L'))
    _, thresh = cv2.threshold(open_cv_image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    coords = cv2.findNonZero(thresh)
    if coords is not None:
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        (h, w) = open_cv_image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(open_cv_image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    else:
        rotated = open_cv_image
    denoised = cv2.medianBlur(rotated, 3)
    thresh = cv2.adaptiveThreshold(denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 4)
    kernel = np.ones((1, 1), np.uint8)
    opening = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel, iterations=1)
    return Image.fromarray(opening)

def load_document(file_path):
    """Loads text from file with OCR if needed."""
    text = ""
    try:
        file_extension = os.path.splitext(file_path)[1].lower()
        if file_extension == '.pdf':
            try:
                reader = PdfReader(file_path)
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
            except Exception:
                pass
            if len(text.strip()) < 100:
                images = convert_from_path(file_path, dpi=300)
                ocr_text = ""
                for img in images:
                    preprocessed_img = advanced_preprocess_for_ocr(img)
                    custom_config = r'--oem 3 --psm 11'
                    ocr_text += pytesseract.image_to_string(preprocessed_img, config=custom_config) + "\n"
                text = ocr_text
        elif file_extension in ['.txt', '.md']:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
        elif file_extension in ['.png', '.jpg', '.jpeg']:
            img = Image.open(file_path)
            preprocessed_img = advanced_preprocess_for_ocr(img)
            custom_config = r'--oem 3 --psm 11'
            text = pytesseract.image_to_string(preprocessed_img, config=custom_config)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")
        return text
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error loading document: {str(e)}")

def detect_intent_simple(query):
    """Simple intent detection."""
    query_lower = query.lower()
    if 'summarize' in query_lower or 'summary' in query_lower or 'tl;dr' in query_lower:
        return 'request_summary'
    if 'quiz' in query_lower or 'test me' in query_lower or 'flashcard' in query_lower:
        return 'request_quiz'
    return 'ask_question'

def generate_content(context, query, intent):
    """Generates response based on intent."""
    global llm_generator, tokenizer

    system_prompt = ""
    user_prompt = ""
    context_text = '\n'.join(context)

    if intent == 'ask_question':
        system_prompt = "You are a knowledgeable and friendly study partner. Explain the answer to the following question in a clear, elaborate, and natural-sounding way, based ONLY on the provided context. Provide code(program) if it is a programming concept else not required. If the context does not contain the information, state that you cannot answer from the provided notes."
        user_prompt = f"Context:\n{context_text}\n\nQuestion: {query}"
    elif intent == 'request_summary':
        system_prompt = "You are a friendly and engaging study partner. Create a concise, easy-to-read summary of the key points from the following context. Use bullet points."
        user_prompt = f"Context:\n{context_text}\n\nSummary:"
    elif intent == 'request_quiz':
        system_prompt = "You are a friendly and engaging study partner. Create an engaging multiple-choice quiz with 3 to 4 questions based on the following context. For each question, provide four options (A, B, C, D), and clearly state the correct answer."
        user_prompt = f"Context:\n{context_text}\n\nQuiz:"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    response = llm_generator(prompt)
    full_response_text = response[0]['generated_text']
    answer = full_response_text[len(prompt):].strip()
    return answer

@app.post("/upload", response_model=UploadResponse)
async def upload_file(file: UploadFile = File(...)):
    """Upload and process a file."""
    global vector_store, chunks_metadata, file_status

    file_id = str(uuid.uuid4())
    file_status[file_id] = "processing"

    try:
        print(f"Processing file: {file.filename}")
        # Save uploaded file temporarily
        temp_path = f"/tmp/{file_id}_{file.filename}"
        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)
        print(f"File saved to {temp_path}")

        # Load and process document
        document_text = load_document(temp_path)
        print(f"Document text length: {len(document_text)}")

        if not document_text.strip():
            raise HTTPException(status_code=400, detail="No text could be extracted from the file.")

        # Chunk text
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=100,
            length_function=len
        )
        chunks = text_splitter.split_text(document_text)
        print(f"Number of chunks: {len(chunks)}")

        # Create embeddings
        embeddings = np.array(embedding_model.embed_documents(chunks))
        print(f"Embeddings shape: {embeddings.shape}")

        # Add to vector store
        ids = [f"{file_id}_{i}" for i in range(len(chunks))]
        vector_store.add_texts(chunks, ids=ids)
        print(f"Added to vector store with ids: {ids[:3]}...")

        # Store metadata
        for i, chunk in enumerate(chunks):
            chunks_metadata.append({
                "id": ids[i],
                "file_id": file_id,
                "chunk_index": i,
                "content": chunk
            })

        # Clean up temp file
        os.remove(temp_path)

        file_status[file_id] = "completed"

        return UploadResponse(
            success=True,
            file_id=file_id,
            message=f"File processed successfully. {len(chunks)} chunks added."
        )

    except Exception as e:
        print(f"Error in upload: {str(e)}")
        import traceback
        traceback.print_exc()
        file_status[file_id] = "failed"
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

@app.post("/query", response_model=QueryResponse)
async def query_notes(request: QueryRequest):
    """Query the notes."""
    global vector_store, chunks_metadata

    if not vector_store or not chunks_metadata:
        raise HTTPException(status_code=400, detail="No documents have been uploaded yet.")

    start_time = time.time()

    # Retrieve relevant chunks
    retrieved_docs = vector_store.similarity_search(request.question, k=3)
    context_chunks = [doc.page_content for doc in retrieved_docs]

    # Detect intent
    intent = detect_intent_simple(request.question)

    # Generate answer
    answer = generate_content(context_chunks, request.question, intent)

    # Prepare sources
    sources = []
    for doc in retrieved_docs:
        # Find metadata for this chunk
        metadata = next((m for m in chunks_metadata if m["content"] == doc.page_content), None)
        if metadata:
            sources.append({
                "file_id": metadata["file_id"],
                "page_number": None,  # Could be enhanced to track page numbers
                "content_snippet": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                "relevance_score": doc.metadata.get("score", 0.0) if hasattr(doc, 'metadata') else 0.0
            })

    processing_time = time.time() - start_time

    return QueryResponse(
        answer=answer,
        sources=sources,
        metadata={
            "processing_time": processing_time,
            "model_used": "Llama-3.2-3B-Instruct"
        }
    )

@app.get("/status/{file_id}", response_model=StatusResponse)
async def get_file_status(file_id: str):
    """Get processing status of a file."""
    if file_id not in file_status:
        raise HTTPException(status_code=404, detail="File not found.")
    return StatusResponse(status=file_status[file_id])

@app.delete("/files/{file_id}")
async def delete_file(file_id: str):
    """Delete a file and its chunks."""
    global vector_store, chunks_metadata, file_status

    # Remove chunks from metadata
    chunks_to_remove = [m for m in chunks_metadata if m["file_id"] == file_id]
    chunk_ids = [m["id"] for m in chunks_to_remove]

    if chunk_ids:
        # Remove from vector store
        vector_store.delete(chunk_ids)

    # Remove from metadata
    chunks_metadata = [m for m in chunks_metadata if m["file_id"] != file_id]

    # Remove status
    if file_id in file_status:
        del file_status[file_id]

    return {"success": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
