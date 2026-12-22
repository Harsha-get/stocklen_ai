
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=5000,
        description="Question about the uploaded PDF"
    )

    document_id: str = Field(
        pattern=r"^[a-f0-9]{64}$",
        description="SHA-256 hash of the uploaded PDF"
    )


class SourceDocument(BaseModel):

    page: int | None = None

    content: str = Field(
        min_length=1
    )


class ChatResponse(BaseModel):

    answer: str

    sources: list[SourceDocument] = Field(
        default_factory=list
    )
