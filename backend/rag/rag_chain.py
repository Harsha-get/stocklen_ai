
from langchain_ollama import ChatOllama

from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import (
    create_stuff_documents_chain
)

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_core.documents import Document

from backend.retrieval.retriever import retrieve_documents


def create_rag_chain():

    # 1. Initialize LLM
    llm = ChatOllama(
        model="llama3.2:latest",
        temperature=0,
        base_url="http://localhost:11434"
    )

    # 2. Define prompt
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            """
            You are StockLens AI, a financial document assistant.

            Follow these instructions:

            - Answer using only the provided context.
            - Never invent financial facts or figures.
            - If the answer is unavailable in the context,
              clearly state that.
            - Preserve financial periods, currencies,
              table labels and units.
            - Identify calculated values as derived values.
            - Explain financial information clearly.
            - Keep answers structured and concise.

            Context:
            {context}
            """
        ),
        (
            "human",
            "{input}"
        )
    ])

    # 3. Create document combination chain
    document_chain = create_stuff_documents_chain(
        llm=llm,
        prompt=prompt
    )

    # 4. Custom retriever
    def get_documents(inputs: dict) -> list[Document]:

        question = inputs.get("input")
        document_id = inputs.get("document_id")

        if not isinstance(question, str) or not question.strip():
            raise ValueError("A valid question is required.")

        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document ID is required.")

        documents = retrieve_documents(
            query=question,
            document_id=document_id
        )

        return documents

    retriever = RunnableLambda(get_documents)

    # 5. Create RAG chain
    rag_chain = create_retrieval_chain(
        retriever=retriever,
        combine_docs_chain=document_chain
    )

    return rag_chain
