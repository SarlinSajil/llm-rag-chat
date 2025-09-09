import streamlit as st
import requests
import json
from typing import Dict, List, Optional
import time

# Check if running in Streamlit context
try:
    from streamlit.runtime.scriptrunner import get_script_run_ctx
    if get_script_run_ctx() is None:
        # Running outside Streamlit context, exit gracefully
        print("Note: This script should be run with 'streamlit run frontend.py'")
        exit(0)
except ImportError:
    # Older Streamlit version
    pass

# Backend API configuration
API_BASE_URL = "http://localhost:8000"


class ChatAPI:
    def __init__(self):
        self.token = None
        self.user_info = None
    
    def register(self, email: str, password: str, full_name: Optional[str] = None) -> Dict:
        """Register a new user"""
        response = requests.post(
            f"{API_BASE_URL}/auth/register",
            json={
                "email": email,
                "password": password,
                "full_name": full_name
            }
        )
        return response.json() if response.status_code == 200 else {"error": response.text}
    
    def login(self, email: str, password: str) -> Dict:
        """Login user and get token"""
        response = requests.post(
            f"{API_BASE_URL}/auth/token",
            data={
                "username": email,
                "password": password
            }
        )
        if response.status_code == 200:
            data = response.json()
            self.token = data["access_token"]
            return data
        return {"error": response.text}
    
    def get_headers(self) -> Dict:
        """Get headers with auth token"""
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}
    
    def get_user_info(self) -> Dict:
        """Get current user information"""
        response = requests.get(
            f"{API_BASE_URL}/auth/me",
            headers=self.get_headers()
        )
        return response.json() if response.status_code == 200 else {"error": response.text}
    
    def upload_document(self, file) -> Dict:
        """Upload a document"""
        files = {"file": file}
        response = requests.post(
            f"{API_BASE_URL}/documents/upload",
            files=files,
            headers=self.get_headers()
        )
        return response.json() if response.status_code == 200 else {"error": response.text}
    
    def get_documents(self) -> List[Dict]:
        """Get user's documents"""
        response = requests.get(
            f"{API_BASE_URL}/documents",
            headers=self.get_headers()
        )
        return response.json() if response.status_code == 200 else []
    
    def get_conversations(self) -> List[Dict]:
        """Get user's conversations"""
        response = requests.get(
            f"{API_BASE_URL}/conversations",
            headers=self.get_headers()
        )
        return response.json() if response.status_code == 200 else []
    
    def get_conversation_messages(self, conversation_id: int) -> List[Dict]:
        """Get messages from a conversation"""
        response = requests.get(
            f"{API_BASE_URL}/conversations/{conversation_id}/messages",
            headers=self.get_headers()
        )
        return response.json() if response.status_code == 200 else []
    
    def send_message(self, message: str, conversation_id: Optional[int] = None) -> Dict:
        """Send a chat message"""
        response = requests.post(
            f"{API_BASE_URL}/chat",
            json={
                "message": message,
                "conversation_id": conversation_id
            },
            headers=self.get_headers()
        )
        return response.json() if response.status_code == 200 else {"error": response.text}


# Initialize API client
if "api" not in st.session_state:
    st.session_state.api = ChatAPI()

# Initialize session state
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "current_conversation_id" not in st.session_state:
    st.session_state.current_conversation_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []


def login_page():
    """Display login/register page"""
    st.title("🤖 LLM RAG Chat")
    st.markdown("### Please login or register to continue")
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
            
            if submitted:
                if email and password:
                    result = st.session_state.api.login(email, password)
                    if "error" in result:
                        st.error(f"Login failed: {result['error']}")
                    else:
                        st.session_state.authenticated = True
                        st.success("Login successful!")
                        st.rerun()
                else:
                    st.error("Please fill in all fields")
    
    with tab2:
        with st.form("register_form"):
            reg_email = st.text_input("Email", key="reg_email")
            reg_full_name = st.text_input("Full Name (Optional)", key="reg_full_name")
            reg_password = st.text_input("Password", type="password", key="reg_password")
            reg_submitted = st.form_submit_button("Register")
            
            if reg_submitted:
                if reg_email and reg_password:
                    result = st.session_state.api.register(
                        reg_email, 
                        reg_password, 
                        reg_full_name if reg_full_name else None
                    )
                    if "error" in result:
                        st.error(f"Registration failed: {result['error']}")
                    else:
                        st.success("Registration successful! Please login.")
                else:
                    st.error("Please fill in all required fields")


def chat_interface():
    """Display main chat interface"""
    st.title("🤖 LLM RAG Chat")
    
    # Sidebar for document management
    with st.sidebar:
        user_info = st.session_state.api.get_user_info()
        if "error" not in user_info:
            st.markdown(f"**Welcome, {user_info.get('full_name', user_info['email'])}!**")
        
        if st.button("Logout", type="secondary"):
            st.session_state.authenticated = False
            st.session_state.api.token = None
            st.rerun()
        
        st.divider()
        
        # Document upload
        st.subheader("📄 Upload Document")
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=["pdf", "txt", "docx"],
            help="Upload PDF, TXT, or DOCX files for RAG"
        )
        
        if uploaded_file is not None:
            if st.button("Upload", type="primary"):
                with st.spinner("Processing document..."):
                    result = st.session_state.api.upload_document(uploaded_file)
                    if "error" in result:
                        st.error(f"Upload failed: {result['error']}")
                    else:
                        st.success("Document uploaded successfully!")
        
        # Document list
        documents = st.session_state.api.get_documents()
        if documents:
            st.subheader("📅 Your Documents")
            for doc in documents:
                st.text(f"{doc['filename']} ({doc['num_chunks']} chunks)")
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant" and "sources" in message:
                if message["sources"]:
                    st.caption("Sources: " + ", ".join(message["sources"]))
    
    # Chat input
    if prompt := st.chat_input("Ask me anything about your documents..."):
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                result = st.session_state.api.send_message(
                    prompt, 
                    st.session_state.current_conversation_id
                )
                
                if "error" in result:
                    response = "Sorry, I encountered an error."
                    sources = []
                else:
                    response = result["response"]
                    sources = result.get("sources", [])
                    st.session_state.current_conversation_id = result["conversation_id"]
                
                st.markdown(response)
                if sources:
                    st.caption("Sources: " + ", ".join(sources))
                
                # Add assistant message
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response,
                    "sources": sources
                })


def main():
    """Main application"""
    st.set_page_config(
        page_title="LLM RAG Chat",
        page_icon="🤖",
        layout="wide"
    )
    
    if not st.session_state.authenticated:
        login_page()
    else:
        chat_interface()


if __name__ == "__main__":
    main()