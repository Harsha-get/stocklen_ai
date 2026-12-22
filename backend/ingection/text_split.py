
import re

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document


def split_documents(
    documents: list[Document],
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> list[Document]:

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size.")

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len
    )

    split_docs = []

    def is_table_separator(line: str) -> bool:
        cells = line.strip().strip("|").split("|")

        return (
            len(cells) > 0
            and all(
                re.fullmatch(r"\s*:?-{3,}:?\s*", cell)
                for cell in cells
            )
        )

    def split_table(lines: list[str], metadata: dict):
        # Header and separator
        header = lines[:2]
        rows = lines[2:]

        current_rows = []

        for row in rows:
            candidate = header + current_rows + [row]

            if len("\n".join(candidate)) > chunk_size and current_rows:

                split_docs.append(
                    Document(
                        page_content="\n".join(header + current_rows),
                        metadata={**metadata, "content_type": "table"}
                    )
                )

                current_rows = [row]

            else:
                current_rows.append(row)

        if current_rows:
            split_docs.append(
                Document(
                    page_content="\n".join(header + current_rows),
                    metadata={**metadata, "content_type": "table"}
                )
            )

    for doc in documents:

        lines = doc.page_content.splitlines()

        text_buffer = []
        i = 0

        def flush_text():
            if not text_buffer:
                return

            text = "\n".join(text_buffer).strip()

            if text:
                chunks = text_splitter.split_text(text)

                for chunk in chunks:
                    split_docs.append(
                        Document(
                            page_content=chunk,
                            metadata={
                                **doc.metadata,
                                "content_type": "text"
                            }
                        )
                    )

            text_buffer.clear()

        while i < len(lines):

            # Check for a Markdown table separator
            if (
                is_table_separator(lines[i])
                and i > 0
                and "|" in lines[i - 1]
            ):

                flush_text()

                # Include the header
                table_lines = [lines[i - 1], lines[i]]
                i += 1

                # Collect table body rows
                while i < len(lines) and "|" in lines[i]:
                    table_lines.append(lines[i])
                    i += 1

                split_table(table_lines, doc.metadata)

            else:
                text_buffer.append(lines[i])
                i += 1

        flush_text()

    return split_docs
