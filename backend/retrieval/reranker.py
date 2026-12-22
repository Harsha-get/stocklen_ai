
from sentence_transformers import CrossEncoder
from langchain_core.documents import Document


# Load the reranker only once
RERANKER_MODEL = CrossEncoder(
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)


def rerank(
    question: str,
    docs: list[Document],
    top_n: int = 4
) -> list[Document]:

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    if top_n <= 0:
        raise ValueError("top_n must be greater than zero.")

    if not docs:
        return []

    # Prepare question-document pairs
    pairs = [
        (question, doc.page_content)
        for doc in docs
    ]

    # Predict relevance scores
    scores = RERANKER_MODEL.predict(pairs)

    # Sort documents by relevance score
    ranked_docs = sorted(
        zip(docs, scores),
        key=lambda item: float(item[1]),
        reverse=True
    )

    # Return top relevant documents
    return [
        doc
        for doc, score in ranked_docs[:top_n]
    ]
