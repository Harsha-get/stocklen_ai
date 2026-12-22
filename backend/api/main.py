
from functools import lru_cache
import hashlib
import logging
import os
import tempfile

from fastapi import FastAPI, HTTPException, UploadFile, File

from backend.api.schemas import (
    ChatRequest,
    ChatResponse,
    SourceDocument
)

from backend.ingection.load import load_pdf
from backend.ingection.text_split import split_documents

from backend.vectorstore.chroma_db import (
    DocumentCollectionNotFoundError,
    create_vector_store
)

from backend.rag.rag_chain import create_rag_chain


# ----------------------------------
# Configuration
# ----------------------------------

app = FastAPI(title="StockLens AI")

logger = logging.getLogger(__name__)

MAX_PDF_SIZE = 20 * 1024 * 1024  # 20 MB


# ----------------------------------
# RAG Chain
# ----------------------------------

@lru_cache(maxsize=1)
def get_rag_chain():
    return create_rag_chain()


# ----------------------------------
# PDF Upload
# ----------------------------------

@app.post("/upload")
def upload_pdf(file: UploadFile = File(...)):

    temp_path = None

    try:
        # Read with a size limit
        pdf_content = file.file.read(MAX_PDF_SIZE + 1)

        if not pdf_content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded PDF is empty."
            )

        if len(pdf_content) > MAX_PDF_SIZE:
            raise HTTPException(
                status_code=413,
                detail="PDF exceeds the 20 MB upload limit."
            )

        # Validate actual PDF signature
        if not pdf_content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file."
            )

        # Generate document ID
        document_id = hashlib.sha256(pdf_content).hexdigest()

        # Save temporary PDF
        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf"
        ) as temp_pdf:

            temp_pdf.write(pdf_content)
            temp_path = temp_pdf.name

        # 1. Load PDF
        documents = load_pdf(temp_path)

        if not documents:
            raise HTTPException(
                status_code=400,
                detail="No content extracted from PDF."
            )

        # 2. Split documents
        chunks = split_documents(documents)

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No document chunks generated."
            )

        # 3. Store in Qdrant
        create_vector_store(
            chunks=chunks,
            document_id=document_id
        )

        # 4. Collect metadata
        total_pages = documents[0].metadata.get("page_count")

        total_tables = sum(
            chunk.metadata.get("content_type") == "table"
            for chunk in chunks
        )

        return {
            "filename": file.filename,
            "document_id": document_id,
            "total_pages": total_pages,
            "total_chunks": len(chunks),
            "total_tables": total_tables,
            "total_text_chunks": len(chunks) - total_tables
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("PDF processing failed")

        raise HTTPException(
            status_code=500,
            detail="PDF processing failed. Check server logs."
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)


# ----------------------------------
# Chat Endpoint
# ----------------------------------

@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:
        # 1. Get cached RAG chain
        rag_chain = get_rag_chain()

        # 2. Execute RAG pipeline
        result = rag_chain.invoke({
            "input": request.question,
            "document_id": request.document_id
        })

        # 3. Extract context
        context = result.get("context", [])

        logger.info("Retrieved documents: %d", len(context))

        if not context:
            return ChatResponse(
                answer=(
                    "I couldn't find relevant information "
                    "in the uploaded document."
                ),
                sources=[]
            )

        # 4. Extract answer
        answer = result.get("answer", "")

        if not isinstance(answer, str) or not answer.strip():
            raise HTTPException(
                status_code=502,
                detail="The language model returned an empty answer."
            )

        # 5. Extract source documents
        sources = []

        for doc in context:

            page = doc.metadata.get("page")

            sources.append(
                SourceDocument(
                    page=page if isinstance(page, int) else None,
                    content=doc.page_content[:500]
                )
            )

        # 6. Return response
        return ChatResponse(
            answer=answer,
            sources=sources
        )

    except HTTPException:
        raise

    except DocumentCollectionNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except Exception:
        logger.exception("RAG processing failed")

        raise HTTPException(
            status_code=500,
            detail="RAG processing failed. Check server logs."
        )
