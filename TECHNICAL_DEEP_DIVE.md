# IntelliLearn Technical Deep Dive: Full Architecture & Workflow

This document provides a highly detailed technical explanation of the **IntelliLearn - Smart Study Assistant** system, covering its modules, algorithms, and data flow.

---

## 🏗️ 1. Overall System Architecture
IntelliLearn follows a decoupled **Client-Server Architecture**.

-   **Frontend**: React (Vite) + TypeScript. Uses **Zustand** for state management and **Tailwind CSS** for the UI. It communicates with the backend via RESTful APIs and **Server-Sent Events (SSE)** for streaming responses.
-   **Backend**: Python **FastAPI**. It is designed for high concurrency using `asyncio`. Heavy CPU-bound tasks (like ML inference) are offloaded to separate threads using `asyncio.to_thread()` to keep the API responsive.

---

## 📄 2. Advanced Document Processing Pipeline
The system doesn't just "read" text; it performs complex pre-processing to ensure high-quality data for the AI.

### A. Extraction Logic (`document_processor.py`)
-   **Direct Extraction**: For standard PDFs, `.docx`, and `.pptx`, it uses libraries like `pypdf`, `python-docx`, and `python-pptx` to pull text metadata.
-   **Scanned Document Fallback**: If a PDF has fewer than 100 characters of text, the system assumes it is a scanned image and triggers the **OCR Pipeline**.

### B. OCR & Computer Vision
For images and scanned PDFs, the system uses **Tesseract OCR** enhanced by **OpenCV**:
1.  **Grayscale & Denoising**: Converts images to L-mode and applies a `medianBlur` to remove noise.
2.  **Deskewing**: Uses `cv2.minAreaRect` to calculate the rotation angle and corrects tilted text.
3.  **Adaptive Thresholding**: Converts the image to binary black-and-white based on local neighborhood brightness, which works better for unevenly lit photos.
4.  **Morphology**: Uses "Opening" operations to clean up tiny artifacts before Tesseract reads the text.

---

## 🔎 3. The RAG Engine (Retrieval-Augmented Generation)

### A. Data Indexing
-   **Recursive Chunking**: Text is split into chunks of **500 characters** with a **100-character overlap**. Overlap ensures that context isn't lost at the split point (e.g., a sentence start/end).
-   **Embeddings**: We use the **BAAI/bge-large-en-v1.5** model, which converts each 500-char chunk into a **1024-dimension vector**.
-   **Vector Database (FAISS)**: These vectors are stored in a **FlatL2 index** (Euclidean distance). When a question is asked, the system finds the **Top 3 (top_k)** most relevant chunks.

### B. Intent Detection & Routing
The system uses a rule-based logic to detect the user's goal from their query:
-   **`request_summary`**: Triggered by keywords like "summarize", "TL;DR".
-   **`request_quiz`**: Triggered by keywords like "quiz", "test me", "practice".
-   **`ask_question`**: Default behavior for general inquiries.

---

## 🤖 4. Large Language Model (LLM) Integration

### A. The "Brain"
The system utilizes **Meta Llama 3.2 3B Instruct**.
-   **Quantization**: It uses 4-bit/8-bit strategies (via Hugging Face) to run efficiently on consumer CPUs/GPUs.
-   **Prompt Engineering**: For each intent, a specific "System Prompt" is used to constrain the AI's behavior. For example, the **Quiz Intent** forces the model to only output multiple-choice questions with 4 options.

### B. Streaming Responses
Instead of waiting for the full response (which takes 5-10 seconds), the system uses **SSE (Server-Sent Events)**.
-   The backend generates tokens in real-time.
-   It yields these tokens one-by-one to the frontend.
-   The frontend appends tokens to the chat bubble, creating a "typing" effect that drastically improves perceived performance.

---

## 📊 5. Technical Specifications Table

| Component | Technical Detail |
| :--- | :--- |
| **LLM Model** | Meta Llama 3.2 3B Instruct |
| **Embedding Model** | BAAI/bge-large-en-v1.5 (1024 dims) |
| **Vector DB** | FAISS (In-Memory) |
| **Chunk Strategy** | 500 characters, 100 overlap |
| **Backend Framework** | FastAPI (Asynchronous) |
| **OCR Tool** | Tesseract v5.0+ |
| **Frontend State** | Zustand |

---

## 🔐 6. Security and Persistence
-   **Session History**: Chat history is stored in-memory (per session) to provide context for follow-up questions.
-   **File Privacy**: Uploaded files are processed in-memory or in temporary directories and can be deleted via API endpoints, which also wipes their vector embeddings from the DB.

---

> [!IMPORTANT]
> This system is designed for **privacy**. Since the LLM can run locally (on CPU/GPU) and the Vector DB is in-memory, your data never has to leave your local environment if configured correctly.
