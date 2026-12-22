
from langchain_core.documents import Document

from backend.vectorstore.chroma_db import load_vector_store
from backend.retrieval.reranker import rerank


def retrieve_documents(
    query: str | dict,
    document_id: str,
    retrieval_k: int = 20,
    top_n: int = 4
) -> list[Document]:

    # 1. Handle query input
    if isinstance(query, dict):
        query = query.get("input", "")

    if not isinstance(query, str) or not query.strip():
        return []

    if not document_id:
        raise ValueError("Document ID is required.")

    if retrieval_k <= 0 or top_n <= 0:
        raise ValueError("Retrieval limits must be positive.")

    # 2. Load vector store
    vector_store = load_vector_store(document_id)

    # 3. Initial hybrid retrieval
    retriever = vector_store.as_retriever(
        search_kwargs={"k": retrieval_k}
    )

    docs = retriever.invoke(query)

    if not docs:
        print("No relevant documents found.")
        return []

    print("Retrieved documents:", len(docs))

    # 4. Rerank retrieved documents
    ranked_docs = rerank(
        question=query,
        docs=docs,
        top_n=top_n
    )

    print("Reranked documents:", len(ranked_docs))

    if not ranked_docs:
        return []

    # 5. Optional neighbouring-page expansion
    anchor_page = ranked_docs[0].metadata.get("page")

    if isinstance(anchor_page, int):

        next_page = anchor_page + 1

        neighbor = next(
            (
                doc for doc in docs
                if doc.metadata.get("page") == next_page
                and doc not in ranked_docs
            ),
            None
        )

        if neighbor:
            ranked_docs.insert(1, neighbor)

    return ranked_docs
