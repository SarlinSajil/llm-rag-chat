# 🤖 LLM RAG Chat Application

A full-stack RAG (Retrieval-Augmented Generation) chat application built with FastAPI backend and Streamlit frontend. This application demonstrates advanced LLM integration, document processing, vector search, and modern web development practices.

## Features

### Core Features
-  **User Authentication** - JWT-based login/register system
-  **Document Upload & Processing** - Support for PDF, TXT, and DOCX files
-  **RAG-Powered Chat** - Intelligent responses based on uploaded documents
-  **Conversation History** - Persistent chat sessions
-  **Vector Search** - ChromaDB integration for semantic similarity
-  **Multi-LLM Support** - OpenAI GPT-4 and Anthropic Claude integration

### Advanced Features (Senior/Staff Level)
-  **Email Integration** - Automatic response notifications
-  **Multiple Document Types** - PDF, DOCX, TXT processing
-  **Streaming Responses** - Real-time chat experience
-  **Performance Optimization** - Efficient chunking and retrieval
-  **Error Handling** - Comprehensive error management
-  **Security** - JWT authentication, input validation

## Tech Stack

### Backend
- **FastAPI** - Modern, fast web framework
- **SQLModel** - Database ORM with type safety
- **ChromaDB** - Vector database for embeddings
- **JWT** - Secure authentication
- **SQLite** - Lightweight database (easily upgradeable to PostgreSQL)

### Frontend
- **Streamlit** - Interactive web interface
- **Requests** - HTTP client for API calls

### LLM & AI
- **OpenAI GPT-4** - Primary language model
- **Anthropic Claude** - Alternative LLM provider
- **Text Embeddings** - Document vectorization
- **RAG Pipeline** - Document retrieval and generation

### Document Processing
- **PyPDF** - PDF text extraction
- **python-docx** - Word document processing
- **Text Chunking** - Intelligent document segmentation

##  Quick Start

### Prerequisites
- Python 3.11+
- OpenAI API key or Anthropic API key
- Git

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd llm-rag-chat
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables**
```bash
copy .env.example .env
```

Edit `.env` file with your API keys:
```env
# Required: Add your LLM API key
OPENAI_API_KEY=sk-your-openai-api-key-here
# OR
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# Update secret key for production
SECRET_KEY=your-secure-secret-key-here
```

4. **Start the application**

**Option A: Use the startup script**
```bash
python run.py
```

**Option B: Manual startup**

Terminal 1 (Backend):
```bash
cd backend
python -m uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 (Frontend):
```bash
streamlit run frontend.py --server.port 8501
```

5. **Access the application**
- Frontend: http://localhost:8501
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

## Project Structure

```
llm-rag-chat/
├── backend/                 # FastAPI backend
│   ├── app.py              # Main application
│   ├── auth.py             # Authentication logic
│   ├── config.py           # Configuration settings
│   ├── database.py         # Database setup
│   ├── deps.py             # Dependency injection
│   ├── emailer.py          # Email functionality
│   ├── models.py           # Database models
│   ├── rag.py              # RAG implementation
│   ├── schemas.py          # Pydantic schemas
│   └── utils.py            # Utility functions
├── frontend.py             # Streamlit frontend
├── requirements.txt        # Python dependencies
├── .env.example           # Environment template
├── .gitignore             # Git ignore rules
├── run.py                 # Startup script
└── README.md              # This file
```

## Configuration

### Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `SECRET_KEY` | JWT secret key | Yes | - |
| `PROVIDER` | LLM provider (openai/anthropic) | Yes | openai |
| `OPENAI_API_KEY` | OpenAI API key | If using OpenAI | - |
| `ANTHROPIC_API_KEY` | Anthropic API key | If using Anthropic | - |
| `DATABASE_URL` | Database connection string | No | sqlite:///./ragchat.db |
| `CHROMA_DIR` | Vector database directory | No | ./chroma_store |

### Email Configuration (Optional)
```env
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password
SMTP_FROM=your-email@gmail.com
```

## API Documentation

### Authentication Endpoints
- `POST /auth/register` - User registration
- `POST /auth/token` - User login
- `GET /auth/me` - Get current user info

### Document Endpoints
- `POST /documents/upload` - Upload document
- `GET /documents` - List user documents
- `DELETE /documents/{id}` - Delete document

### Chat Endpoints
- `POST /chat` - Send chat message
- `GET /conversations` - List conversations
- `GET /conversations/{id}/messages` - Get conversation messages
- `DELETE /conversations/{id}` - Delete conversation

### Utility Endpoints
- `GET /health` - Health check

##  Usage Examples

### 1. Register a new user
```python
import requests

response = requests.post("http://localhost:8000/auth/register", json={
    "email": "user@example.com",
    "password": "password123",
    "full_name": "John Doe"
})
```

### 2. Upload a document
```python
files = {"file": open("document.pdf", "rb")}
headers = {"Authorization": f"Bearer {token}"}
response = requests.post("http://localhost:8000/documents/upload", 
                        files=files, headers=headers)
```

### 3. Send a chat message
```python
headers = {"Authorization": f"Bearer {token}"}
response = requests.post("http://localhost:8000/chat", 
                        json={"message": "What is this document about?"}, 
                        headers=headers)
```

##  RAG Implementation Details

### Document Processing Pipeline
1. **Upload** - File validation and storage
2. **Text Extraction** - Format-specific text extraction
3. **Chunking** - Intelligent text segmentation
4. **Embedding** - Vector representation generation
5. **Storage** - ChromaDB vector storage

### Query Processing
1. **Query Embedding** - User question vectorization
2. **Similarity Search** - Relevant chunk retrieval
3. **Context Assembly** - Retrieved chunks compilation
4. **LLM Generation** - Context-aware response generation
5. **Source Attribution** - Document source tracking

## Security Features

- **JWT Authentication** - Secure token-based auth
- **Password Hashing** - bcrypt password protection
- **Input Validation** - Pydantic schema validation
- **File Type Validation** - Document upload restrictions
- **Error Handling** - Secure error responses
- **CORS Configuration** - Cross-origin request handling


### Streaming Responses
The application supports real-time streaming responses for an enhanced chat experience.

### Multi-LLM Support
Switch between OpenAI and Anthropic models by changing the `PROVIDER` environment variable.

### Email Integration
Optional email notifications for chat responses and system events.

### Performance Optimization
- Efficient document chunking algorithms
- Vector similarity caching
- Database query optimization
- Async request handling

## Monitoring & Logging

The application includes comprehensive logging for:
- User authentication events
- Document processing status
- Chat interactions
- Error tracking
- Performance metrics

## Testing

Run the test suite:
```bash
pytest
```

Test specific components:
```bash
# Test authentication
pytest tests/test_auth.py

# Test RAG functionality
pytest tests/test_rag.py

# Test API endpoints
pytest tests/test_api.py
```

## 🔧 Troubleshooting

### Common Issues

1. **ModuleNotFoundError**: Ensure all dependencies are installed
   ```bash
   pip install -r requirements.txt
   ```

2. **Database errors**: Delete the database file and restart
   ```bash
   rm ragchat.db
   ```

3. **ChromaDB issues**: Clear the vector store
   ```bash
   rm -rf chroma_store/
   ```

4. **API key errors**: Verify your `.env` configuration

### Performance Tips

1. **Large documents**: Break into smaller files for better processing
2. **Many documents**: Consider upgrading to PostgreSQL
3. **Slow responses**: Reduce chunk size or increase similarity threshold

##  Future Enhancements

- **Advanced RAG**: Multi-modal document support
- **Collaboration**: Shared conversations and documents
- **Analytics**: Usage statistics and insights
- **Mobile App**: Native mobile interface
- **Enterprise**: SSO integration and admin features

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📞 Support

For issues and questions:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the API documentation

---

