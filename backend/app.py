from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import select, Session, desc, asc
from typing import Optional, List
import json
import asyncio
import httpx

from .database import init_db, get_session
from .models import User, Conversation, Message, Document
from .schemas import UserCreate, UserOut, Token, ChatRequest, ChatResponse, ConversationOut, DocumentOut
from .auth import get_password_hash, verify_password, create_access_token, get_current_user
from .deps import get_db, get_user
from .config import settings
from .utils import extract_text, chunk_text
from .rag import add_chunks, retrieve
from .emailer import send_email


app = FastAPI(title="LLM RAG Chat API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    init_db()


# Authentication endpoints
@app.post("/auth/register", response_model=UserOut)
async def register(
    user_data: UserCreate,
    session: Session = Depends(get_session)
):
    # Check if user already exists
    existing_user = session.exec(select(User).where(User.email == user_data.email)).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    user = User(
        email=user_data.email,
        hashed_password=hashed_password,
        full_name=user_data.full_name
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    
    return user


@app.post("/auth/token", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session)
):
    # Authenticate user
    user = session.exec(select(User).where(User.email == form_data.username)).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer"}


@app.get("/auth/me", response_model=UserOut)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    return current_user


# Document endpoints
@app.post("/documents/upload", response_model=DocumentOut)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Read file content
    file_bytes = await file.read()
    
    # Extract text from file
    try:
        text_content = extract_text(file_bytes, file.content_type or "text/plain")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to extract text from file: {str(e)}"
        )
    
    # Create document record
    if current_user.id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not properly authenticated"
        )
    
    document = Document(
        user_id=current_user.id,
        filename=file.filename or "unknown",
        mime_type=file.content_type or "text/plain",
        num_chunks=0
    )
    session.add(document)
    session.commit()
    session.refresh(document)
    
    # Chunk the text and add to vector store
    chunks = chunk_text(text_content)
    try:
        if document.id is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Document ID not available"
            )
        num_chunks = add_chunks(current_user.id, document.id, chunks, document.filename)
        document.num_chunks = num_chunks
        session.add(document)
        session.commit()
        session.refresh(document)
    except Exception as e:
        # Rollback if vector store fails
        session.delete(document)
        session.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {str(e)}"
        )
    
    return document


@app.get("/documents", response_model=List[DocumentOut])
async def list_documents(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    documents = session.exec(
        select(Document).where(Document.user_id == current_user.id)
    ).all()
    return documents


@app.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    document = session.get(Document, document_id)
    if not document or document.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    session.delete(document)
    session.commit()
    return {"message": "Document deleted successfully"}


# Conversation endpoints
@app.get("/conversations", response_model=List[ConversationOut])
async def list_conversations(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    conversations = session.exec(
        select(Conversation)
        .where(Conversation.user_id == current_user.id)
        .order_by(desc(Conversation.created_at))
    ).all()
    return conversations


@app.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Verify conversation belongs to user
    conversation = session.get(Conversation, conversation_id)
    if not conversation or conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    messages = session.exec(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(asc(Message.created_at))
    ).all()
    return messages


@app.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    conversation = session.get(Conversation, conversation_id)
    if not conversation or conversation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    # Delete all messages in conversation
    messages = session.exec(select(Message).where(Message.conversation_id == conversation_id)).all()
    for message in messages:
        session.delete(message)
    
    session.delete(conversation)
    session.commit()
    return {"message": "Conversation deleted successfully"}


# Chat endpoint with streaming support
@app.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    # Get or create conversation
    conversation = None
    if request.conversation_id:
        conversation = session.get(Conversation, request.conversation_id)
        if not conversation or conversation.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
    else:
        # Create new conversation
        if current_user.id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not properly authenticated"
            )
        conversation = Conversation(
            user_id=current_user.id,
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message
        )
        session.add(conversation)
        session.commit()
        session.refresh(conversation)
    
    # Save user message
    if conversation.id is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Conversation ID not available"
        )
    user_message = Message(
        conversation_id=conversation.id,
        role="user",
        content=request.message
    )
    session.add(user_message)
    session.commit()
    
    # Retrieve relevant documents
    if current_user.id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not properly authenticated"
        )
    docs, metas = retrieve(current_user.id, request.message)
    sources = [meta.get("filename", "Unknown") for meta in metas]
    
    # Prepare context for LLM
    context = "\n\n".join(docs) if docs else "No relevant documents found."
    
    # Generate response using LLM
    try:
        if settings.PROVIDER == "openai":
            response_text = await generate_openai_response(request.message, context)
        elif settings.PROVIDER == "anthropic":
            response_text = await generate_anthropic_response(request.message, context)
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Invalid LLM provider configured"
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate response: {str(e)}"
        )
    
    # Save assistant message
    assistant_message = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=response_text
    )
    session.add(assistant_message)
    session.commit()
    
    return ChatResponse(
        conversation_id=conversation.id,
        response=response_text,
        sources=list(set(sources))  # Remove duplicates
    )


# Streaming chat endpoint (bonus feature)
@app.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    async def generate_stream():
        # Get or create conversation
        conversation = None
        if request.conversation_id:
            conversation = session.get(Conversation, request.conversation_id)
            if not conversation or conversation.user_id != current_user.id:
                yield f"data: {{\"error\": \"Conversation not found\"}}\n\n"
                return
        else:
            # Create new conversation
            if current_user.id is None:
                yield f"data: {{\"error\": \"User not properly authenticated\"}}\n\n"
                return
            conversation = Conversation(
                user_id=current_user.id,
                title=request.message[:50] + "..." if len(request.message) > 50 else request.message
            )
            session.add(conversation)
            session.commit()
            session.refresh(conversation)
        
        # Save user message
        if conversation.id is None:
            yield f"data: {{\"error\": \"Conversation ID not available\"}}\n\n"
            return
        user_message = Message(
            conversation_id=conversation.id,
            role="user",
            content=request.message
        )
        session.add(user_message)
        session.commit()
        
        # Retrieve relevant documents
        if current_user.id is None:
            yield f"data: {{\"error\": \"User not properly authenticated\"}}\n\n"
            return
        docs, metas = retrieve(current_user.id, request.message)
        sources = [meta.get("filename", "Unknown") for meta in metas]
        
        # Send initial metadata
        yield f"data: {{\"conversation_id\": {conversation.id}, \"sources\": {json.dumps(sources)}}}\n\n"
        
        # Prepare context for LLM
        context = "\n\n".join(docs) if docs else "No relevant documents found."
        
        # Generate streaming response
        try:
            if settings.PROVIDER == "openai":
                async for chunk in generate_openai_stream(request.message, context):
                    yield f"data: {{\"content\": {json.dumps(chunk)}}}\n\n"
            elif settings.PROVIDER == "anthropic":
                async for chunk in generate_anthropic_stream(request.message, context):
                    yield f"data: {{\"content\": {json.dumps(chunk)}}}\n\n"
            else:
                yield f"data: {{\"error\": \"Invalid LLM provider configured\"}}\n\n"
                return
        except Exception as e:
            yield f"data: {{\"error\": \"Failed to generate response: {str(e)}\"}}\n\n"
            return
        
        # Signal end of stream
        yield f"data: {{\"done\": true}}\n\n"
    
    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


# LLM helper functions
async def generate_openai_response(user_message: str, context: str) -> str:
    """Generate response using OpenAI API"""
    if not settings.OPENAI_API_KEY:
        raise Exception("OpenAI API key not configured")
    
    system_prompt = f"""You are a helpful AI assistant. Use the following context to answer the user's question. If the context doesn't contain relevant information, say so.

Context:
{context}

Please provide a helpful and accurate response based on the context above."""
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": settings.OPENAI_CHAT_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                "max_tokens": 1000,
                "temperature": 0.7
            },
            timeout=30.0
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]


async def generate_anthropic_response(user_message: str, context: str) -> str:
    """Generate response using Anthropic Claude API"""
    if not settings.ANTHROPIC_API_KEY:
        raise Exception("Anthropic API key not configured")
    
    prompt = f"""You are a helpful AI assistant. Use the following context to answer the user's question. If the context doesn't contain relevant information, say so.

Context:
{context}

User question: {user_message}

Please provide a helpful and accurate response based on the context above."""
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            },
            json={
                "model": settings.ANTHROPIC_CHAT_MODEL,
                "max_tokens": 1000,
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            },
            timeout=30.0
        )
        response.raise_for_status()
        data = response.json()
        return data["content"][0]["text"]


# Streaming helper functions
async def generate_openai_stream(user_message: str, context: str):
    """Generate streaming response using OpenAI API"""
    if not settings.OPENAI_API_KEY:
        raise Exception("OpenAI API key not configured")
    
    system_prompt = f"""You are a helpful AI assistant. Use the following context to answer the user's question. If the context doesn't contain relevant information, say so.

Context:
{context}

Please provide a helpful and accurate response based on the context above."""
    
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": settings.OPENAI_CHAT_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                "max_tokens": 1000,
                "temperature": 0.7,
                "stream": True
            },
            timeout=30.0
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]  # Remove "data: " prefix
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        if "choices" in data and len(data["choices"]) > 0:
                            delta = data["choices"][0].get("delta", {})
                            if "content" in delta:
                                yield delta["content"]
                    except json.JSONDecodeError:
                        continue


async def generate_anthropic_stream(user_message: str, context: str):
    """Generate streaming response using Anthropic Claude API"""
    if not settings.ANTHROPIC_API_KEY:
        raise Exception("Anthropic API key not configured")
    
    prompt = f"""You are a helpful AI assistant. Use the following context to answer the user's question. If the context doesn't contain relevant information, say so.

Context:
{context}

User question: {user_message}

Please provide a helpful and accurate response based on the context above."""
    
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "Content-Type": "application/json",
                "anthropic-version": "2023-06-01"
            },
            json={
                "model": settings.ANTHROPIC_CHAT_MODEL,
                "max_tokens": 1000,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "stream": True
            },
            timeout=30.0
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_str = line[6:]  # Remove "data: " prefix
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        if "delta" in data and "text" in data["delta"]:
                            yield data["delta"]["text"]
                    except json.JSONDecodeError:
                        continue


# Health check
@app.get("/health")
async def health_check():
    return {"status": "healthy"}