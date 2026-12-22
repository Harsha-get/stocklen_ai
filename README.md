<<<<<<< HEAD
# EquityLens AI

EquityLens AI is a document-grounded financial analysis assistant that lets users upload annual reports or other financial PDFs and ask natural-language questions about their contents. The application combines dense and sparse retrieval, cross-encoder reranking, and a local large language model to generate focused answers with page-level source references.

Built with a FastAPI backend and Streamlit frontend, the project is designed to reduce hallucinations by returning answers only from the uploaded document's retrieved context.

## Why This Project

Financial reports are typically long, highly structured documents containing tables, risk factors, management commentary, and multi-page disclosures. Manually locating specific metrics or statements is time-consuming, while general-purpose chatbots may provide unsupported answers.

EquityLens AI solves this problem through a document-aware retrieval pipeline:

- Processes uploaded PDFs into searchable text chunks
- Retrieves relevant passages using hybrid dense and sparse search
- Reranks passages with a cross-encoder model
- Generates answers only from the retrieved evidence
- Presents source excerpts and page numbers in the chat interface
- Keeps uploaded documents separate using SHA-256 document identifiers

## Key Features

- **PDF document ingestion** with page-aware metadata
- **Financial document Q&A** through a conversational interface
- **Hybrid retrieval** combining semantic embeddings and BM25 sparse search
- **Deep-learning reranking** using `cross-encoder/ms-marco-MiniLM-L-6-v2`
- **Local LLM inference** through Ollama with `qwen3-vl:2b`
- **Grounded responses** that avoid unsupported information
- **Source citations** with page numbers and relevant text excerpts
- **Document isolation** using content-based SHA-256 IDs
- **Conversation history** maintained in the Streamlit session
- **REST API** for document upload and retrieval-augmented chat

## System Architecture

```text
Streamlit Frontend
        |
        | HTTP POST /upload and /chat
        v
FastAPI Backend
        |
        +--> PDF Loading and Text Chunking
        |       |
        |       v
        |    Ollama Embeddings
        |       |
        |       v
        +--> Qdrant Hybrid Vector Store
                |
                |  Top-20 retrieval
                v
          Cross-Encoder Reranking
                |
                |  Top relevant passages
                v
        Qwen3-VL via Ollama
                |
                v
      Answer + Page-level Sources
```

## Retrieval Pipeline

1. **Document upload:** The Streamlit frontend sends the PDF to the FastAPI `/upload` endpoint.
2. **Content hashing:** The backend creates a SHA-256 identifier from the PDF bytes.
3. **PDF extraction:** PyPDFLoader extracts text while preserving page metadata.
4. **Chunking:** Recursive text splitting creates 1,000-character chunks with 200-character overlap.
5. **Hybrid indexing:** Ollama embeddings and BM25 sparse vectors are stored in a document-specific Qdrant collection.
6. **Candidate retrieval:** The retriever fetches 20 relevant passages for a user question.
7. **Reranking:** A MiniLM cross-encoder reranks candidates and returns the top passages.
8. **Neighbor expansion:** When useful, a passage from the next page is added to preserve nearby context.
9. **Answer generation:** A local Qwen3-VL model generates an answer strictly from the retrieved context.
10. **Source response:** The API returns the answer plus page numbers and source excerpts.

## Technology Stack

| Area | Technology |
| --- | --- |
| Backend API | FastAPI, Uvicorn, Pydantic |
| Frontend | Streamlit |
| PDF Processing | PyPDFLoader |
| Chunking | LangChain text splitters |
| Dense Embeddings | Ollama - `embeddinggemma-2:740m` |
| Sparse Retrieval | BM25 with FastEmbed |
| Vector Database | Qdrant (persistent local storage) |
| Reranking | Sentence Transformers CrossEncoder |
| Language Model | Ollama - `qwen3-vl:2b` |
| HTTP Client | Requests |
| Language | Python |

## Project Structure

```text
equitylens-ai/
├── backend/
│   ├── api/
│   │   ├── main.py          # FastAPI upload and chat endpoints
│   │   └── schemas.py       # Request and response models
│   ├── ingection/
│   │   ├── load.py          # PDF loading
│   │   ├── text_split.py    # Text chunking
│   │   └── embeding.py      # Ollama embedding configuration
│   ├── rag/
│   │   └── rag_chain.py     # Prompt and RAG chain
│   ├── retrieval/
│   │   ├── retriever.py     # Hybrid retrieval and reranking workflow
│   │   └── reranker.py      # Cross-encoder reranking
│   └── vectorstore/
│       └── chroma_db.py     # Persistent Qdrant vector-store operations
├── frontend/
│   └── app.py               # Streamlit user interface
├── data/
│   └── raw/                 # Optional raw data directory
├── QdrantStore/             # Persistent vector database
├── requirements.txt
└── README.md
```

## Prerequisites

- Windows 10/11 or a compatible development environment
- Python 3.10 or later
- Ollama installed and running
- At least 8 GB RAM recommended
- Internet access for the initial download of Ollama models and Hugging Face reranker assets

## Installation

### 1. Clone the Repository

```powershell
git clone https://github.com/Harsha-get/equitylens-ai.git
cd equitylens-ai
```

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Python Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Install and Start Ollama

Install Ollama, ensure it is running locally, and download the required models:

```powershell
ollama pull qwen3-vl:2b
ollama pull embeddinggemma-2:740m
ollama serve
```

The backend expects Ollama at `http://localhost:11434`.

## Running the Application

Start the FastAPI backend from the project root:

```powershell
uvicorn backend.api.main:app --reload --host 0.0.0.0 --port 8000
```

In a second terminal, start the Streamlit frontend:

```powershell
streamlit run frontend/app.py
```

Open:

- **Streamlit UI:** http://localhost:8501
- **API documentation:** http://localhost:8000/docs

## API Overview

### Upload a PDF

```http
POST /upload
Content-Type: multipart/form-data
```

Response fields include:

- `filename`
- `document_id`
- `total_pages`
- `total_chunks`

### Ask a Question

```http
POST /chat
Content-Type: application/json
```

```json
{
  "question": "What were the company's major revenue drivers?",
  "document_id": "<64-character SHA-256 document ID>"
}
```

The response contains a grounded answer and a list of source passages with page numbers.

## Example Use Cases

- Summarize management discussion and key annual report highlights
- Compare financial metrics mentioned across sections
- Locate revenue, profit, debt, or cash-flow disclosures
- Find risk factors and forward-looking statements
- Ask document-specific questions about a single company report
- Review an uploaded report with supporting page references

## Resume Highlights

- Designed and implemented an end-to-end RAG application using FastAPI, Streamlit, LangChain, Ollama, and Qdrant.
- Built a document-isolated retrieval system using SHA-256 identifiers and persistent per-document vector collections.
- Implemented a two-stage retrieval pipeline with dense semantic search, BM25 sparse search, and cross-encoder reranking.
- Integrated a local large language model to generate context-grounded financial document answers.
- Developed REST endpoints for PDF ingestion and chat while returning source excerpts and page-level citations.
- Built an interactive frontend with document status, conversation history, upload processing, and source review.

## Current Limitations

- Answers are limited to information available in the uploaded PDF.
- Scanned PDFs require OCR before text extraction for reliable results.
- Tables or heavily formatted documents may lose some layout information during parsing.
- The application is optimized for one document at a time in a user session.
- Performance depends on local hardware and Ollama model availability.

## Future Improvements

- Add document and conversation history persistence
- Support OCR for scanned financial reports
- Improve table extraction and structured financial metric handling
- Add source confidence indicators and answer verification
- Enable multi-document retrieval and comparative analysis
- Add Docker Compose deployment and automated tests
- Integrate monitoring, authentication, and cloud vector-store options

## License

This project is currently available for educational and personal portfolio use.
=======
# stocklen_ai
>>>>>>> origin/main
