# IntelliLearn — Smart Study Assistant

> AI-powered study companion that transforms your documents into a grounded, citation-backed Q&A system using Structure-Aware Retrieval-Augmented Generation (RAG).

## Architecture

```
┌─────────────────────────────────┐     ┌──────────────────────────────────────────────┐
│        frontend (React)         │     │              backend (FastAPI)               │
│                                 │     │                                              │
│  ┌───────────┐  ┌────────────┐  │     │  ┌──────────────────┐  ┌──────────────────┐  │
│  │  Upload   │  │    Chat    │◄─┼─────┼─►│ Document         │  │ Structure-Aware  │  │
│  │  Zone     │  │  Interface │  │ SSE │  │ Processor & OCR  │  │ Section Chunking │  │
│  └───────────┘  └────────────┘  │     │  └──────────────────┘  └────────┬─────────┘  │
│  ┌───────────┐  ┌────────────┐  │     │                                 ▼            │
│  │  Document │  │    Chat    │  │     │  ┌────────────────────────────────────────┐  │
│  │  Sidebar  │  │  History   │  │     │  │  Hybrid Retrieval / Full-Context Bypass│  │
│  └───────────┘  └────────────┘  │     │  │  • <=2,500 tokens: Full ordered context │  │
└─────────────────────────────────┘     │  │  • >2,500 tokens: FAISS + BM25Okapi    │  │
                                        │  └──────────────────┬─────────────────────┘  │
                                        │                     ▼                        │
                                        │  ┌────────────────────────────────────────┐  │
                                        │  │  LLM Generation (Qwen2.5-7B HF API     │  │
                                        │  │  or 4-bit Qwen2.5-3B on CUDA)          │  │
                                        │  └────────────────────────────────────────┘  │
                                        └──────────────────────────────────────────────┘
```

## Features

- **Multi-Format Document Upload** — Upload PDF, TXT, MD, DOCX, PPTX, and image files
- **OCR Support** — Automatic text extraction from scanned PDFs and images via Tesseract
- **Structure-Aware Chunking** — Detects Markdown, all-caps, numbered, bold, and page/slide boundaries to prevent cross-section bleed
- **Adaptive Retrieval** — Bypasses top-k truncation for documents `<= 2,500` tokens; uses intent-aware hybrid `FAISS` + `BM25Okapi` ranking for larger documents
- **Entity-Isolated Grounded Generation** — Strict prompt guardrails prevent cross-entity attribution bleed and output clean refusals when evidence is absent
- **Streaming Responses & Citations** — Real-time SSE token streaming with `file_name`, `page`, `section`, and `snippet` citations
- **Chat History & Export** — Persistent chat sessions with Markdown/plain-text export

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui, Framer Motion, Zustand |
| Backend | FastAPI, Python 3.10+, LangChain, PyTorch, BitsAndBytes (4-bit NF4) |
| Chunking & Retrieval | Structure-Aware Section Splitter, 2,500-Token Full-Context Bypass, `FAISS` Dense Search + `BM25Okapi` Lexical Ranking |
| LLM | Configurable: `Qwen/Qwen2.5-7B-Instruct` (HF Inference API, `meta-llama/Llama-3.1-8B-Instruct` fallback) or local 4-bit quantized `Qwen/Qwen2.5-3B-Instruct` on CUDA |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2` |

## RAG Evaluation Benchmark

Evaluated across 3 multi-domain documents (structured resume, >2,500-token technical study guide, and API architecture spec) and 14 queries covering exhaustive list extraction, entity-isolated attribution, multi-hop synthesis, summarization, quiz generation, and unanswerable refusals:

| Metric | Measured Value | Target | Status |
| :--- | :---: | :---: | :---: |
| Retrieval Recall | **100.00%** | >= 95.00% | PASS |
| Answer Fact Recall | **86.97%** | - | INFO |
| Cross-Entity Bleed Rate | **0.00%** | 0.00% | PASS |
| Refusal Accuracy | **100.00%** | 100.00% | PASS |
| Median Retrieval Latency | **0.46 ms** | - | INFO |
| Median End-to-End Latency | **5,315.27 ms** | - | INFO |

Run the reproducible benchmark locally:

```bash
python backend/eval/run_eval.py
```

## Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** and npm
- **Hugging Face Token** (`HF_TOKEN`) for `Qwen/Qwen2.5-7B-Instruct` Inference API, or an NVIDIA CUDA GPU for local 4-bit `Qwen/Qwen2.5-3B-Instruct` fallback

### 1. Clone the Repository

```bash
git clone https://github.com/revanthajoe/Smart_Study_Assistant.git
cd Smart_Study_Assistant
```

### 2. Backend Setup

```bash
# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and optionally set HF_TOKEN

# Start the backend
cd backend
python main.py
```

The API will be available at `http://localhost:8000`.

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env

# Start development server
npm run dev
```

The app will be available at `http://localhost:8080`.

### 4. Docker Setup

```bash
cp .env.example .env
docker compose up --build
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check & system status |
| `POST` | `/upload` | Upload a document |
| `GET` | `/files` | List uploaded files |
| `GET` | `/status/{file_id}` | Check file processing status |
| `DELETE` | `/files/{file_id}` | Delete a file cleanly from FAISS & metadata |
| `POST` | `/query` | Ask a question with structured citations |
| `POST` | `/query/stream` | Ask a question (SSE streaming with citations) |
| `GET` | `/chat/sessions` | List chat sessions |
| `POST` | `/chat/sessions` | Create new chat session |
| `GET` | `/chat/sessions/{id}` | Get session history |
| `DELETE` | `/chat/sessions/{id}` | Delete a session |

## Documentation

- [API Documentation](docs/API_DOCUMENTATION.md)
- [Security Guide](docs/SECURITY_GUIDE.md)
- [Technical Deep Dive](docs/TECHNICAL_DEEP_DIVE.md)
- [Environment Variables](.env.example)

## License

This project is for educational purposes.
