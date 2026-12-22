from pathlib import Path

from backend.ingection.load import load_pdf
from backend.ingection.text_split import split_documents
from backend.vectorstore.chroma_db import create_vector_store

from pathlib import Path

PDF_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "raw"
    / "infosys_style_financial_statement_sample_20_pages.pdf"
)

document_id = "infosys_report"

# Load PDF
documents = load_pdf(str(PDF_PATH))

# Split into chunks
chunks = split_documents(documents)

# Create vector store
create_vector_store(chunks, document_id)