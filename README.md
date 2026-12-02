# 🔐 Secure Corporate Docs AI Assistant

An AI-powered document intelligence system designed to make corporate document management smarter, faster, and more accessible.

The **Secure Corporate Docs AI Assistant** uses Retrieval-Augmented Generation (RAG) to understand corporate documents, retrieve relevant information, and generate context-aware answers to user queries.

Instead of manually searching through lengthy PDF documents, users can upload documents and interact with them through a conversational AI interface.

## 🚀 Features

- **PDF Document Processing:** Extracts text from uploaded PDF documents using pdfplumber.
- **OCR Support:** Extracts text from scanned documents and images using RapidOCR.
- **Semantic Search:** Uses Sentence Transformers to generate meaningful document embeddings.
- **Vector Database:** Stores and retrieves document embeddings using ChromaDB.
- **RAG Architecture:** Retrieves relevant document context before generating answers.
- **AI-Powered Responses:** Uses Llama 3.3 70B Instruct through an Azure-compatible REST API.
- **Interactive Interface:** Built using Streamlit for an easy-to-use chat experience.
- **Persistent Storage:** Maintains document embeddings using ChromaDB persistent storage.

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | User interface |
| ChromaDB | Vector database |
| Sentence Transformers | Text embeddings |
| all-MiniLM-L6-v2 | Embedding model |
| pdfplumber | PDF text extraction |
| RapidOCR | Optical Character Recognition |
| Llama 3.3 70B Instruct | AI response generation |
| REST API | Model communication |

## 🧠 How It Works

The system follows a Retrieval-Augmented Generation (RAG) pipeline.

1. **Document Upload:** User uploads a corporate PDF.
2. **Text Extraction:** Text is extracted using pdfplumber.
3. **OCR Processing:** Scanned documents are processed using RapidOCR.
4. **Text Chunking:** Extracted content is divided into smaller chunks.
5. **Embedding Generation:** Sentence Transformers converts text chunks into vector embeddings.
6. **Vector Storage:** Embeddings are stored in ChromaDB.
7. **Semantic Retrieval:** Relevant document chunks are retrieved based on the user's question.
8. **Answer Generation:** Retrieved context is sent to Llama 3.3 70B Instruct to generate a relevant response.

## 🏗️ System Architecture

```text
        User
         |
         v
   Streamlit Interface
         |
         v
    PDF Upload
         |
         v
   Document Processing
    /           \
pdfplumber     RapidOCR
    \           /
         |
         v
     Text Chunking
         |
         v
  Sentence Transformers
         |
         v
      ChromaDB
         |
         v
    User Question
         |
         v
   Semantic Retrieval
         |
         v
   Relevant Context
         |
         v
  Llama 3.3 70B Instruct
         |
         v
   AI Generated Answer
```

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/secure-corporate-docs-ai.git
cd secure-corporate-docs-ai
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

Windows:
```bash
venv\Scripts\activate
```

Linux/macOS:
```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

Create a `.env` file and add your API configuration.

```env
API_KEY=your_api_key
API_ENDPOINT=your_api_endpoint
```

Never upload API keys, passwords, certificates, or other confidential credentials to GitHub.

### 5. Run the application

```bash
streamlit run app.py
```

## 📁 Project Structure

```text
secure-corporate-docs-ai/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
│
├── chroma_db/
│
└── assets/
```

*Note: Adjust the structure to match the actual files and folders in your project.*

## 🎯 Project Objectives

- Reduce manual effort in searching corporate documents.
- Enable natural-language interaction with PDF documents.
- Improve information retrieval using semantic search.
- Generate context-aware responses using LLMs.
- Demonstrate the practical application of RAG in enterprise document intelligence.

## 🔒 Security Considerations

The project is designed with corporate document handling in mind.

- Keep API credentials in environment variables.
- Avoid committing confidential corporate documents.
- Exclude sensitive files and local databases from public repositories.
- Configure access controls before deploying with real enterprise data.

**Important:** This project should not be considered production-ready enterprise security without additional authentication, authorization, encryption, access isolation, and security testing.

## 🔮 Future Improvements

- User authentication and role-based access control.
- Document-level access permissions.
- Source citations for generated answers.
- Support for multiple document formats.
- Improved document encryption and secure storage.
- Conversation history and document management.
- Cloud deployment.

## 👨‍💻 Author

Developed as an AI-based document intelligence project exploring Retrieval-Augmented Generation, semantic search, vector databases, OCR, and Large Language Models.

## 📄 License

This project is licensed under the MIT License.
