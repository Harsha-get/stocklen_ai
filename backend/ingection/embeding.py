
from langchain_ollama import OllamaEmbeddings
from langchain_core.documents import Document


def get_embeddings() -> OllamaEmbeddings:

    return OllamaEmbeddings(
        model="embeddinggemma-2:740m",
        base_url="http://localhost:11434"
    )


def embed_text(
    split_docs: list[Document],
    embeddings: OllamaEmbeddings
) -> list[list[float]]:

    if not split_docs:
        raise ValueError("No documents available for embedding.")

    texts = [doc.page_content for doc in split_docs]

    vectors = embeddings.embed_documents(texts)

    return vectors
