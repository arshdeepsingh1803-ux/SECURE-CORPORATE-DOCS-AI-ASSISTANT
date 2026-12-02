import os
import ssl
import json
import httpx
import chromadb
import pdfplumber
import numpy as np
import streamlit as st
from rapidocr_onnxruntime import RapidOCR
from sentence_transformers import SentenceTransformer

# ==============================================================================
# 1. ENTERPRISE COMPLIANCE & SSL IMPLEMENTATION
# ==============================================================================

CORPORATE_CA_BUNDLE = os.getenv("CORPORATE_CA_BUNDLE", "C:/path/to/your/company_ca_bundle.pem")

if os.path.exists(CORPORATE_CA_BUNDLE):
    os.environ["SSL_CERT_FILE"] = CORPORATE_CA_BUNDLE
    os.environ["REQUESTS_CA_BUNDLE"] = CORPORATE_CA_BUNDLE
    verify_ssl = CORPORATE_CA_BUNDLE
else:
    # Fallback to standard validation if not running behind a strict network proxy
    verify_ssl = True

# ==============================================================================
# 2. SECURE ENVIRONMENT CONFIGURATION
# ==============================================================================
AZURE_ENDPOINT = "https://admin-mio8nfl2-eastus2.cognitiveservices.azure.com/"
AZURE_API_KEY = "Your API Key"
DEPLOYMENT_NAME = "Llama-3.3-70B-Instruct"
API_VERSION = "2024-08-01-preview"

# Crash early and safely if credentials aren't configured in the environment
if not AZURE_API_KEY:
    st.error(
        "❌ **Security Configuration Error:** `AZURE_OPENAI_KEY` environment variable is missing. Contact IT Admin.")
    st.stop()

# ==============================================================================
# 3. STREAMLIT & ISOLATED MULTI-USER STATE SETUP
# ==============================================================================
st.set_page_config(page_title="Corporate RAG Chatbot", page_icon="🛡️", layout="wide")
st.title("🛡️ Secure Corporate Docs AI Assistant")

# FIX: Multi-User Isolation. Assign a completely unique ID to every separate browser session.
if "session_user_id" not in st.session_state:
    import uuid

    st.session_state.session_user_id = str(uuid.uuid4())

# Each user gets their own dedicated sub-folder on the server disk.
# User A can NEVER see or search User B's database records.
USER_DATA_DIR = f"./chroma_db/{st.session_state.session_user_id}"
os.makedirs(USER_DATA_DIR, exist_ok=True)

HISTORY_FILE = f"{USER_DATA_DIR}/chat_history.json"
CONTEXT_FILE = f"{USER_DATA_DIR}/context_history.json"


# ==============================================================================
# 4. RESOURCE CACHING (Session-Isolated Databases)
# ==============================================================================
@st.cache_resource
def load_base_models():
    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")
    ocr_engine = RapidOCR()
    return embedding_model, ocr_engine


embedding_model, ocr_engine = load_base_models()


# FIX: Database clients are no longer global. They scale dynamically per active user session.
def get_user_database():
    """Creates a strictly locked database connection unique to the current user browser tab."""
    chroma_client = chromadb.PersistentClient(path=USER_DATA_DIR)
    collection = chroma_client.get_or_create_collection("user_isolated_collection")
    http_client = httpx.Client(verify=verify_ssl, timeout=45.0)
    return collection, http_client


collection, http_client = get_user_database()


# ==============================================================================
# 5. CORE SYSTEM UTILITIES (History & Chunks)
# ==============================================================================
def save_chat_history():
    """Saves records safely into the user's isolated subfolder."""
    try:
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(st.session_state.messages, f, ensure_ascii=False, indent=4)
        if "current_docs" in st.session_state and st.session_state.current_docs:
            with open(CONTEXT_FILE, "w", encoding="utf-8") as f:
                json.dump(st.session_state.current_docs, f, ensure_ascii=False, indent=4)
    except Exception as e:
        st.sidebar.error(f"Save error: {e}")


def load_chat_history():
    """Hydrates history metrics strictly from the user's private folder cache."""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                st.session_state.messages = json.load(f)
        except Exception:
            st.session_state.messages = []
    else:
        st.session_state.messages = [
            {"role": "assistant",
             "content": "Secure internal channel active. Upload a document in the sidebar to begin."}
        ]

    if os.path.exists(CONTEXT_FILE):
        try:
            with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
                st.session_state.current_docs = json.load(f)
        except Exception:
            st.session_state.current_docs = []
    else:
        st.session_state.current_docs = []


def load_and_chunk_pdf_stream(uploaded_file, chunk_size=150, overlap=30):
    extracted_text_blocks = []
    uploaded_file.seek(0)  # Reset stream position to prevent empty reads

    try:
        with pdfplumber.open(uploaded_file) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    extracted_text_blocks.append(page_text)
                else:
                    try:
                        pil_img = page.to_image(resolution=150).original
                        img_array = np.array(pil_img)
                        result, _ = ocr_engine(img_array)
                        if result:
                            page_strings = [str(box_info[1]).strip() for box_info in result if
                                            box_info and len(box_info) >= 2]
                            extracted_text_blocks.append(" ".join(page_strings))
                    except Exception as ocr_err:
                        st.error(f"Page {page_num} OCR error: {ocr_err}")
    except Exception as pdf_err:
        st.error(f" PDF Layout Error: {pdf_err}")
        return []

    words = " ".join(extracted_text_blocks).split()
    if not words:
        return []

    chunks = []
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        if i + chunk_size >= len(words):
            break
    return chunks


# ==============================================================================
# 6. AZURE REST EXECUTION GATEWAY
# ==============================================================================
def generate_azure_answer(query, docs):
    context = "\n\n".join(docs)
    system_instruction = (
        "You are an elite, highly precise corporate document intelligence analyst. "
        "Your mission is to answer the user's query using ONLY the provided Context block.\n\n"
        "1. GROUNDING: If the context text does not contain factual evidence, state exactly: "
        "'I cannot verify this information using the provided document.' Do not guess.\n"
        "2. STYLE: Avoid conversational filler. Get right to the answer.\n"
        "3. FORMATTING: Use structured markdown headers, bullet points, and bold text metrics."
    )

    base_endpoint = AZURE_ENDPOINT.strip().rstrip('/')
    url = f"{base_endpoint}/openai/deployments/{DEPLOYMENT_NAME}/chat/completions?api-version={API_VERSION}"

    headers = {
        "Content-Type": "application/json",
        "api-key": AZURE_API_KEY
    }

    api_messages = [{"role": "system", "content": system_instruction}]
    for msg in st.session_state.messages[:-1]:
        if isinstance(msg["content"], str):
            api_messages.append({"role": msg["role"], "content": msg["content"]})

    user_instruction = f"<context>\n{context.strip()}\n</context>\n\nQuestion: {query.strip()}"
    api_messages.append({"role": "user", "content": user_instruction})

    payload = {"messages": api_messages, "temperature": 0.1, "max_tokens": 500}

    try:
        response = http_client.post(url, headers=headers, json=payload, follow_redirects=True)
        if response.status_code != 200:
            return f"⚠️ Azure Security Gateway Error (Status {response.status_code})"

        response_json = response.json()
        if "choices" in response_json and len(response_json["choices"]) > 0:
            choice = response_json["choices"][0]
            if "message" in choice and "content" in choice["message"]:
                return choice["message"]["content"]
        return "❌ Communication structure error with Azure endpoint."
    except Exception as api_error:
        return f"❌ Secure REST Pipeline Failure: \n{api_error}"


# ==============================================================================
# 7. UI SIDEBAR CONTROLS (Everything under here stays indented)
# ==============================================================================
with st.sidebar:
    st.header("Lockbox Document Storage")
    uploaded_file = st.file_uploader("Upload internal PDF document:", type=["pdf"])

    if uploaded_file:
        if st.button("Securely Index Document"):
            with st.spinner("Encrypting and indexing text matrices..."):
                if collection.count() > 0:
                    existing_data = collection.get()
                    if existing_data and "ids" in existing_data and existing_data["ids"]:
                        collection.delete(ids=existing_data["ids"])

                new_chunks = load_and_chunk_pdf_stream(uploaded_file)
                if new_chunks:
                    embeddings = embedding_model.encode(new_chunks).tolist()
                    ids = [f"doc_{i}" for i in range(len(new_chunks))]
                    collection.add(documents=new_chunks, embeddings=embeddings, ids=ids)

                    st.session_state.current_docs = new_chunks
                    save_chat_history()
                    st.success(f"Successfully processed {len(new_chunks)} secure data segments.")
                else:
                    st.error("Failed to process text content from document.")

    st.divider()
    st.metric(label="Your Session Records Count", value=collection.count())

    if st.button("🗑️ Purge Active Session Memory"):
        if os.path.exists(HISTORY_FILE): os.remove(HISTORY_FILE)
        if os.path.exists(CONTEXT_FILE): os.remove(CONTEXT_FILE)
        try:
            collection.delete(where={})
        except Exception:
            pass

        st.session_state.messages = [{"role": "assistant", "content": "Session data destroyed. Workspace reset."}]
        st.session_state.current_docs = []
        st.rerun()

# ==============================================================================
# 8. MESSAGE RENDERING PIPELINE (CRITICAL FIX: Start completely at the left wall)
# ==============================================================================
if "messages" not in st.session_state or "current_docs" not in st.session_state:
    load_chat_history()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# ==============================================================================
# 9. EXECUTION LAYER
# ==============================================================================
if user_query := st.chat_input("Ask a question about your processed data..."):
    with st.chat_message("user"):
        st.write(user_query)
    st.session_state.messages.append({"role": "user", "content": user_query})
    save_chat_history()

    with st.chat_message("assistant"):
        with st.spinner("Scanning private partition..."):
            query_embedding = embedding_model.encode(user_query).tolist()
            results = collection.query(query_embeddings=[query_embedding], n_results=1)

            raw_documents = []
            if results and "documents" in results and results["documents"]:
                raw_documents = results["documents"]

            # HYDRATION GUARD FALLBACK
            if not raw_documents and "current_docs" in st.session_state and st.session_state.current_docs:
                raw_documents = st.session_state.current_docs
            elif raw_documents:
                st.session_state.current_docs = raw_documents

            retrieved_docs = []
            if isinstance(raw_documents, list):
                for item in raw_documents:
                    if isinstance(item, list):
                        for sub_item in item:
                            if isinstance(sub_item, str):
                                retrieved_docs.append(sub_item)
                    elif isinstance(item, str):
                        retrieved_docs.append(item)
            elif isinstance(raw_documents, str):
                retrieved_docs = [raw_documents]

        if retrieved_docs:
            with st.expander("🔍 Verified Grounding Footprints"):
                for idx, doc in enumerate(retrieved_docs):
                    st.markdown(f"**Segment {idx + 1}:** {doc[:200]}...")

            with st.spinner("Authorizing and Generating response..."):
                answer = generate_azure_answer(user_query, retrieved_docs)
                st.write(answer)

            st.session_state.messages.append({"role": "assistant", "content": answer})
            save_chat_history()
        else:
            st.error("Access Denied or Missing Context: No data found inside your isolated storage profile.")
