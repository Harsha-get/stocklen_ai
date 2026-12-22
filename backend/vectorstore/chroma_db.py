
from pathlib import Path
from functools import lru_cache
import re
import uuid

from qdrant_client import QdrantClient

from langchain_qdrant import (
    QdrantVectorStore,
    RetrievalMode,
    FastEmbedSparse
)

from langchain_core.documents import Document

from backend.ingection.embeding import get_embeddings


# ----------------------------------
# Configuration
# ----------------------------------

COLLECTION_NAME = "stocklens_documents"

DB_PATH = str(
    Path(__file__).resolve().parents[2] / "QdrantStore"
)


# ----------------------------------
# Custom Exception
# ----------------------------------

class DocumentCollectionNotFoundError(LookupError):
    pass


# ----------------------------------
# Input Validation
# ----------------------------------

def validate_document_id(document_id: str) -> None:

    if not document_id:
        raise ValueError("Document ID is required.")

    if not re.fullmatch(r"[a-zA-Z0-9_-]+", document_id):
        raise ValueError("Invalid document ID.")


# ----------------------------------
# Qdrant Client
# ----------------------------------

@lru_cache(maxsize=1)
def get_qdrant_client() -> QdrantClient:

    Path(DB_PATH).mkdir(parents=True, exist_ok=True)

    return QdrantClient(path=DB_PATH)


# ----------------------------------
# Embedding Models
# ----------------------------------

@lru_cache(maxsize=1)
def get_sparse_embeddings():

    return FastEmbedSparse(
        model_name="Qdrant/bm25"
    )


def get_dense_embeddings():

    return get_embeddings()


# ----------------------------------
# Collection Name
# ----------------------------------

def _collection_name(document_id: str) -> str:

    validate_document_id(document_id)

    return f"{COLLECTION_NAME}_{document_id}"


# ----------------------------------
# Create Vector Store
# ----------------------------------

def create_vector_store(
    chunks: list[Document],
    document_id: str
) -> None:

    validate_document_id(document_id)

    if not chunks:
        raise ValueError("No document chunks provided.")

    # Close any previously cached local client before opening
    # another client for the same local Qdrant database.
    close_qdrant_client()

    collection_name = _collection_name(document_id)

    embedding_model = get_dense_embeddings()
    sparse_embedding = get_sparse_embeddings()

    chunk_ids = [
        str(
            uuid.uuid5(
                uuid.NAMESPACE_URL,
                f"{document_id}:{index}"
            )
        )
        for index in range(len(chunks))
    ]

    vector_store = None

    try:
        vector_store = QdrantVectorStore.from_documents(
            documents=chunks,
            embedding=embedding_model,
            sparse_embedding=sparse_embedding,
            path=DB_PATH,
            collection_name=collection_name,
            retrieval_mode=RetrievalMode.HYBRID,
            ids=chunk_ids,
            force_recreate=True
        )

        print(f"Successfully stored {len(chunks)} chunks.")

    finally:
        if vector_store is not None:
            vector_store.client.close()



# ----------------------------------
# Load Existing Vector Store
# ----------------------------------

def load_vector_store(
    document_id: str
) -> QdrantVectorStore:

    validate_document_id(document_id)

    collection_name = _collection_name(document_id)

    client = get_qdrant_client()

    if not client.collection_exists(collection_name):

        raise DocumentCollectionNotFoundError(
            f"Collection for document {document_id} not found."
        )

    vector_store = QdrantVectorStore(
        client=client,
        collection_name=collection_name,
        embedding=get_dense_embeddings(),
        sparse_embedding=get_sparse_embeddings(),
        retrieval_mode=RetrievalMode.HYBRID
    )

    return vector_store


# ----------------------------------
# Close Qdrant Client
# ----------------------------------

def close_qdrant_client():

    if get_qdrant_client.cache_info().currsize:

        client = get_qdrant_client()

        client.close()

        get_qdrant_client.cache_clear()
