# IntelliLearn - Smart Study Assistant: Project Walkthrough

**IntelliLearn** is a sophisticated **Retrieval-Augmented Generation (RAG)** application designed to help users study more effectively. It transforms static documents (PDFs, TXT, images, etc.) into an interactive AI knowledge base that you can "chat" with.

## 🚀 What is this Project?
Imagine you have a 100-page textbook. Instead of reading the whole thing to find one specific detail, you upload it to IntelliLearn. The system "reads" and indexes the book, allowing you to ask questions like "Summarize the third chapter" or "What are the three main causes of the French Revolution mentioned in the text?"

The AI gives you answers **strictly based on the content of your documents**, reducing the risk of "hallucinations" (the AI making things up).

---

## 🛠️ High-Level Workflow
The application follows a structured data pipeline to process your documents and provide answers.

### 1. Document Ingestion (The "Learning" Phase)
- **Upload**: You upload a document (PDF, TXT, DOCX, or even a picture via OCR).
- **Extraction**: The system extracts raw text from the file. If it's an image, it uses **OCR (Optical Character Recognition)** to "see" the text.
- **Chunking**: The text is broken down into small, manageable pieces (chunks). This is done so the AI can pinpoint exactly where a piece of information is located.
- **Embedding**: Each chunk is converted into a list of numbers called an **Embedding**. This represents the *meaning* or *semantics* of the text.
- **Indexing**: These embeddings are stored in a **Vector Database (FAISS)**, which allows for lightning-fast mathematical searches later.

### 2. Retrieval & Generation (The "Querying" Phase)
- **Question**: You ask a question (e.g., "What is photosynthesis?").
- **Vector Search**: The system converts your question into an embedding and searches the Vector DB for the chunks that are mathematically most "similar" to your question.
- **Prompting**: The system takes those specific chunks and your question, then wraps them in a "prompt" for the LLM.
- **Generation**: The **Large Language Model (Llama 3.2)** reads the prompt and generates a natural-sounding answer *using only the provided chunks as context*.

### 3. User Interface (The "Interaction" Phase)
- **Streaming**: Answers appear one word at a time (streaming) to make it feel real-time.
- **History**: The system remembers your previous questions within a session to maintain context (e.g., "Tell me more about the first point").
- **Citations**: The UI shows you *which chunks* of which documents were used to generate the answer.

---

## 🏗️ Technical Architecture
The project is split into two main parts:

### 1. Backend (`/backend`)
- **Python (FastAPI)**: A high-performance web framework used to build the API.
- **LangChain**: The "glue" that connects documents, vector databases, and LLMs.
- **FAISS**: The vector database used for efficient similarity searches.
- **Meta Llama 3.2 3B**: The brains of the operation—a powerful, lightweight LLM.

### 2. Frontend (`/Frontend`)
- **React + Tailwind CSS**: A modern web framework for building a sleek, responsive, and "glassmorphic" UI.
- **TypeScript**: Ensures code reliability by adding static types.
- **Zustand**: Manages the application's "state" (e.g., which file is uploaded, current chat messages).

---

## 🧠 Key Technical Terms
If you're new to AI, here's a quick cheat sheet:

| Term | Simple Explanation |
| :--- | :--- |
| **RAG** | **Retrieval-Augmented Generation**. A technique where AI "looks up" information in a private database before answering. |
| **LLM** | **Large Language Model**. A type of AI (like GPT or Llama) trained on massive amounts of text to understand and generate language. |
| **Embeddings** | Turning words into numbers so a computer can "measure" how similar two sentences are. |
| **Vector Database** | A specialized database designed to store and search through embeddings quickly. |
| **OCR** | **Optical Character Recognition**. Technology that converts text in images or scans into editable text. |
| **Token** | The basic unit of text that an AI processes (roughly 0.75 words). |
| **Quantization** | Making a large AI model smaller so it can run on more modest hardware (like your laptop). |

---

## 📁 Project Structure Breakdown
- **`backend/`**: Contains the API logic, document processing, and RAG engine.
- **`Frontend/`**: The web interface code.
- **`MLModels/`**: Experimental notebooks where different AI models and techniques were tested.
- **`.env`**: Configuration file for API keys (e.g., your Hugging Face token).
- **`requirements.txt` / `package.json`**: Lists of libraries needed to run the project.

---

> [!TIP]
> To get started, make sure you have your **Hugging Face Token** ready and follow the steps in the **Getting Started** section of the `README.md`.
