
from pathlib import Path

from docling.document_converter import DocumentConverter
from langchain_core.documents import Document


def load_pdf(file_path: str) -> list[Document]:

    path = Path(file_path)

    # 1. Validate file existence
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    # 2. Validate file extension
    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    # 3. Initialize Docling converter
    converter = DocumentConverter()

    # 4. Convert PDF
    result = converter.convert(str(path))

    # 5. Extract Markdown content
    markdown_content = result.document.export_to_markdown()

    # 6. Validate extracted content
    if not markdown_content.strip():
        raise ValueError("No content extracted from PDF.")

    # 7. Get page count
    page_count = len(result.document.pages)

    # 8. Create LangChain Document
    document = Document(
        page_content=markdown_content,
        metadata={
            "source": str(path),
            "file_name": path.name,
            "loader": "docling",
            "page_count": page_count
        }
    )

    return [document]
