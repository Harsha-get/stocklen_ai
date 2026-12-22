
import streamlit as st
import requests
import hashlib
import os


# ==========================================
# CONFIGURATION
# ==========================================

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

UPLOAD_TIMEOUT = 300
CHAT_TIMEOUT = 300


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="StockLens AI",
    page_icon="📊",
    layout="wide"
)


# ==========================================
# SESSION STATE
# ==========================================

if "load_pdf" not in st.session_state:
    st.session_state.load_pdf = False

if "document_info" not in st.session_state:
    st.session_state.document_info = None

if "messages" not in st.session_state:
    st.session_state.messages = []


# ==========================================
# API FUNCTIONS
# ==========================================

def upload_document(pdf_content, filename):

    response = requests.post(
        f"{BACKEND_URL}/upload",
        files={
            "file": (
                filename,
                pdf_content,
                "application/pdf"
            )
        },
        timeout=UPLOAD_TIMEOUT
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("document_id"):
        raise ValueError("Backend did not return a document ID.")

    return result


def send_question(question, document_id):

    response = requests.post(
        f"{BACKEND_URL}/chat",
        json={
            "question": question,
            "document_id": document_id
        },
        timeout=CHAT_TIMEOUT
    )

    response.raise_for_status()

    result = response.json()

    if "answer" not in result:
        raise ValueError("Backend response does not contain an answer.")

    return result


def display_sources(sources):

    if not sources:
        return

    with st.expander("📚 View Sources"):

        for index, source in enumerate(sources, start=1):

            page = source.get("page")

            if page is None:
                page = "Unknown"

            st.markdown(f"**Source {index} | Page: {page}**")

            st.write(source.get("content", ""))

            if index != len(sources):
                st.divider()


# ==========================================
# HEADER
# ==========================================

st.title("📊 StockLens AI")

st.caption(
    "AI-powered financial document intelligence"
)

st.divider()


# ==========================================
# SIDEBAR - PDF UPLOAD
# ==========================================

with st.sidebar:

    st.header("📄 Document Upload")

    uploaded_pdf = st.file_uploader(
        "Upload your financial report",
        type=["pdf"],
        help="Upload an annual report or financial statement."
    )

    if uploaded_pdf is not None:

        pdf_content = uploaded_pdf.getvalue()

        # Generate SHA-256 hash
        pdf_hash = hashlib.sha256(pdf_content).hexdigest()

        previous_hash = (
            st.session_state.document_info.get("hash")
            if st.session_state.document_info
            else None
        )

        # Check whether a new PDF needs processing
        should_upload = (
            not st.session_state.load_pdf
            or st.session_state.document_info is None
            or pdf_hash != previous_hash
        )

        if should_upload:

            # Clear previous document state
            st.session_state.load_pdf = False
            st.session_state.document_info = None
            st.session_state.messages = []

            with st.spinner("Processing financial document..."):

                try:

                    upload_result = upload_document(
                        pdf_content,
                        uploaded_pdf.name
                    )

                    st.session_state.document_info = {
                        "filename": uploaded_pdf.name,
                        "hash": pdf_hash,
                        "document_id": upload_result["document_id"],
                        "total_pages": upload_result.get("total_pages"),
                        "total_chunks": upload_result.get("total_chunks"),
                        "total_tables": upload_result.get("total_tables")
                    }

                    st.session_state.load_pdf = True

                    st.success("Document processed successfully!")

                    st.rerun()

                except requests.exceptions.HTTPError as e:

                    error_detail = (
                        e.response.text
                        if e.response is not None
                        else str(e)
                    )

                    st.error(
                        f"Backend processing error: {error_detail}"
                    )

                except requests.exceptions.RequestException as e:

                    st.error(
                        f"Could not connect to backend: {e}"
                    )

                except (ValueError, KeyError) as e:

                    st.error(
                        f"Invalid backend response: {e}"
                    )

                except Exception as e:

                    st.error(f"Unexpected error: {e}")

    # --------------------------------------
    # DOCUMENT INFORMATION
    # --------------------------------------

    if st.session_state.load_pdf and st.session_state.document_info:

        st.divider()

        st.subheader("📋 Document Information")

        info = st.session_state.document_info

        st.write(f"**File:** {info['filename']}")

        st.write(f"**Pages:** {info['total_pages']}")

        st.write(f"**Chunks:** {info['total_chunks']}")

        st.write(f"**Tables:** {info['total_tables']}")

        st.divider()

        if st.button("🗑️ Clear Conversation", use_container_width=True):

            st.session_state.messages = []

            st.rerun()


# ==========================================
# MAIN CHAT INTERFACE
# ==========================================

if not st.session_state.load_pdf:

    st.info(
        "👈 Upload a financial PDF from the sidebar "
        "to start analysing your document."
    )

    st.markdown(
        """
        ### What can StockLens AI do?

        - 📊 Analyse financial reports.
        - 💰 Extract revenue and profit information.
        - 📈 Understand financial performance.
        - 🔍 Find specific information in documents.
        - 📚 Provide answers with source references.
        """
    )

else:

    document_info = st.session_state.document_info

    st.success(
        f"Currently analysing: **{document_info['filename']}**"
    )

    st.markdown("### 💬 Ask your financial questions")

    # --------------------------------------
    # DISPLAY CHAT HISTORY
    # --------------------------------------

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message.get("sources"):
                display_sources(message["sources"])

    # --------------------------------------
    # USER QUESTION
    # --------------------------------------

    prompt = st.chat_input(
        "Ask about your financial report..."
    )

    if prompt:

        # Store user message
        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):
            st.markdown(prompt)

        # ----------------------------------
        # SEND QUESTION TO BACKEND
        # ----------------------------------

        with st.chat_message("assistant"):

            with st.spinner(
                "🔍 Analysing your financial document..."
            ):

                try:

                    result = send_question(
                        question=prompt,
                        document_id=document_info["document_id"]
                    )

                    answer = result["answer"]

                    sources = result.get("sources", [])

                    if not isinstance(answer, str) or not answer.strip():
                        raise ValueError(
                            "The backend returned an empty answer."
                        )

                    # Display answer
                    st.markdown(answer)

                    # Display sources
                    display_sources(sources)

                    # Store assistant response
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources
                    })

                except requests.exceptions.HTTPError as e:

                    status_code = (
                        e.response.status_code
                        if e.response is not None
                        else "Unknown"
                    )

                    error_detail = (
                        e.response.text
                        if e.response is not None
                        else str(e)
                    )

                    st.error(
                        f"Backend error ({status_code}): {error_detail}"
                    )

                except requests.exceptions.Timeout:

                    st.error(
                        "The request timed out. "
                        "Try again or check whether Ollama is responding."
                    )

                except requests.exceptions.ConnectionError:

                    st.error(
                        "Cannot connect to FastAPI. "
                        "Check whether your backend is running."
                    )

                except (ValueError, KeyError) as e:

                    st.error(
                        f"Invalid backend response: {e}"
                    )

                except Exception as e:

                    st.error(
                        f"Unexpected error: {e}"
                    )
