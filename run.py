#!/usr/bin/env python3
"""
LLM RAG Chat Application Runner
Starts both backend and frontend services
"""

import subprocess
import sys
import time
import os
from pathlib import Path


def main():
    """Run the LLM RAG Chat application"""
    print("🤖 Starting LLM RAG Chat Application")
    print("=" * 50)
    
    # Change to project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    backend_process = None  # Initialize to None
    
    try:
        # Start backend in background
        print("🚀 Starting FastAPI backend...")
        backend_process = subprocess.Popen([
            sys.executable, "-m", "uvicorn", 
            "backend.app:app", 
            "--host", "127.0.0.1", 
            "--port", "8000"
        ], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        
        # Wait a moment for backend to start
        time.sleep(3)
        
        # Check if backend started successfully
        if backend_process.poll() is None:
            print("✅ Backend started successfully on http://127.0.0.1:8000")
        else:
            print("❌ Backend failed to start")
            return 1
        
        # Start Streamlit frontend
        print("🎨 Starting Streamlit frontend...")
        print("📱 Opening browser at http://localhost:8501")
        print("\n" + "="*50)
        print("💡 To stop the application, press Ctrl+C")
        print("="*50)
        
        # Set environment variables to avoid prompts
        env = os.environ.copy()
        env['STREAMLIT_BROWSER_GATHER_USAGE_STATS'] = 'false'
        env['STREAMLIT_SERVER_HEADLESS'] = 'false'
        
        # Start Streamlit (this will block)
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "frontend.py",
            "--server.port", "8501",
            "--server.address", "localhost"
        ], env=env)
        
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    except Exception as e:
        print(f"❌ Error occurred: {e}")
        return 1
    finally:
        # Clean up backend process
        if backend_process is not None:
            try:
                backend_process.terminate()
                backend_process.wait(timeout=5)  # Wait up to 5 seconds
            except subprocess.TimeoutExpired:
                # Force kill if it doesn't terminate gracefully
                backend_process.kill()
                backend_process.wait()
            except Exception as e:
                print(f"⚠️  Warning: Could not clean up backend process: {e}")
        print("👋 Application stopped")


if __name__ == "__main__":
    sys.exit(main())