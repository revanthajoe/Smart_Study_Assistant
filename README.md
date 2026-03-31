# IntelliLearn - Smart Study Assistant

> AI-powered study companion that transforms your documents into an intelligent Q&A system using Retrieval-Augmented Generation (RAG).

## Architecture

```
┌─────────────────────────────────┐     ┌──────────────────────────────────┐
│         Frontend (React)        │     │        Backend (FastAPI)          │
│                                 │     │                                  │
│  ┌───────────┐  ┌────────────┐ │     │  ┌────────────┐ ┌─────────────┐ │
│  │  Upload    │  │   Chat     │ │◄───►│  │  Document  │ │  RAG Engine │ │
│  │  Zone      │  │  Interface │ │     │  │  Processor │ │  (LangChain)│ │
│  └───────────┘  └────────────┘ │     │  └────────────┘ └─────────────┘ │
│  ┌───────────┐  ┌────────────┐ │     │  ┌────────────┐ ┌─────────────┐ │
│  │  Document  │  │   Chat     │ │     │  │    FAISS   │ │  Llama 3.2  │ │
│  │  Sidebar   │  │  History   │ │     │  │  VectorDB  │ │  3B Instruct│ │
│  └───────────┘  └────────────┘ │     │  └────────────┘ └─────────────┘ │
└─────────────────────────────────┘     └──────────────────────────────────┘
```

## Features

- **Document Upload** — Upload PDF, TXT, MD, DOCX, PPTX, and image files
- **OCR Support** — Automatic text extraction from scanned PDFs and images
- **AI-Powered Q&A** — Ask questions about your uploaded documents
- **Smart Intent Detection** — Automatically detects summaries, quizzes, and questions
- **Chat History** — Persistent chat sessions with conversation context
- **Streaming Responses** — Real-time token-by-token response streaming
- **Source Citations** — See which document chunks informed each answer
- **Dark/Light Theme** — Beautiful glassmorphic UI with theme support
- **Export Chat** — Download conversations as Markdown or plain text

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui, Framer Motion, Zustand |
| Backend | FastAPI, Python 3.10+, LangChain, FAISS, Sentence Transformers |
| LLM | Meta Llama 3.2 3B Instruct (via Hugging Face) |
| Embeddings | BAAI/bge-large-en-v1.5 |

## Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+** and npm
- **Hugging Face account** with access to `meta-llama/Llama-3.2-3B-Instruct`

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/IntelliLearn-Smart_Study_Assistant.git
cd IntelliLearn-Smart_Study_Assistant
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
# Edit .env and add your HF_TOKEN

# Start the backend
cd backend
python main.py
```

The API will be available at `http://localhost:8000`.

### 3. Frontend Setup

```bash
cd Frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env

# Start development server
npm run dev
```

The app will be available at `http://localhost:8080`.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check & system status |
| `POST` | `/upload` | Upload a document |
| `GET` | `/files` | List uploaded files |
| `GET` | `/status/{file_id}` | Check file processing status |
| `DELETE` | `/files/{file_id}` | Delete a file |
| `POST` | `/query` | Ask a question |
| `POST` | `/query/stream` | Ask a question (SSE streaming) |
| `GET` | `/chat/sessions` | List chat sessions |
| `POST` | `/chat/sessions` | Create new chat session |
| `GET` | `/chat/sessions/{id}` | Get session history |
| `DELETE` | `/chat/sessions/{id}` | Delete a session |

## Environment Variables

See [`.env.example`](.env.example) for all configuration options.

## License

This project is for educational purposes.
