# Doc-Hub

An AI-powered document management and semantic search platform with RAG (Retrieval-Augmented Generation) capabilities. Upload documents, perform intelligent searches, and get AI-generated answers with inline citations.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)
![React](https://img.shields.io/badge/React-18+-61DAFB.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## Features

- **Semantic Search**: AI-powered search across all documents with inline `[1][2]` citations
- **Document Management**: Upload, view, and delete documents with full lifecycle support
- **Multi-Source Connectors**: Ingest from S3, Confluence, SharePoint, Google Drive
- **Offline Mode**: Run fully offline with Ollama for local LLM inference
- **OCR Support**: Extract text from scanned PDFs using Tesseract
- **Modern React Frontend**: Clean, responsive UI for document management and chat
- **Multiple LLM Support**: OpenAI, Google Gemini, and Ollama integration

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+ (for frontend)
- [Ollama](https://ollama.com/) (optional, for offline mode)

### Backend Setup

```bash
# Clone the repository
git clone https://github.com/andrepiper/Doc-Hub.git
cd Doc-Hub

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Run the server
uvicorn app.main:app --reload
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173` for the frontend UI, or `http://localhost:8000/docs` for the API documentation.

## Environment Variables

| Variable          | Description                               | Required                             |
| :---------------- | :---------------------------------------- | :----------------------------------- |
| `OFFLINE_RAG`     | Enable offline mode with local embeddings | No (default: false)                  |
| `OPENAI_API_KEY`  | OpenAI API key for GPT models             | No\*                                 |
| `GEMINI_API_KEY`  | Google Gemini API key                     | No\*                                 |
| `OLLAMA_BASE_URL` | Ollama server URL                         | No (default: http://localhost:11434) |
| `OLLAMA_MODEL`    | Ollama model to use                       | No (default: llama3.2)               |

\*At least one LLM provider is required unless using offline mode.

## API Endpoints

| Endpoint                    | Method | Description                        |
| :-------------------------- | :----- | :--------------------------------- |
| `/api/v1/documents`         | GET    | List all documents                 |
| `/api/v1/documents`         | POST   | Upload a document                  |
| `/api/v1/documents/{id}`    | DELETE | Delete a document                  |
| `/api/v1/search`            | POST   | Search all docs with cited answers |
| `/api/v1/connectors/ingest` | POST   | One-time ingestion from connector  |
| `/api/v1/sync/jobs`         | POST   | Create scheduled sync job          |
| `/api/v1/sync/jobs`         | GET    | List all sync jobs                 |

## Architecture

```
Doc-Hub/
├── app/
│   ├── api/v1/endpoints/    # REST API routes
│   ├── connectors/          # S3, Confluence, SharePoint, GDrive
│   ├── services/            # Business logic (LLM, Vector Store, Sync)
│   ├── core/                # Configuration
│   └── models/              # Pydantic schemas
├── frontend/                # React + TypeScript frontend
├── tests/                   # API tests
├── Dockerfile               # Container configuration
└── requirements.txt         # Python dependencies
```

## Docker

```bash
docker build -t doc-hub .
docker run -p 8000:8000 -e OPENAI_API_KEY=your_key doc-hub
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
