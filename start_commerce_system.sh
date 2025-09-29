#!/bin/bash

# MCP Commerce System - Complete Startup Script
# Starts both MCP server and Streamlit client

set -e

echo "🚀 Starting MCP Commerce System..."

# Check if virtual environment exists
if [ ! -d "mcp" ]; then
    echo "❌ Virtual environment 'mcp' not found. Please run setup first:"
    echo "   python3 -m venv mcp"
    echo "   source mcp/bin/activate"
    echo "   pip install -r requirements.txt"
    exit 1
fi

# Activate virtual environment
source mcp/bin/activate

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "⚠️  No .env file found. Copying from .env.example..."
    cp .env.example .env
    echo "📝 Please edit .env file and add your OpenAI API key"
fi

# Function to cleanup processes on exit
cleanup() {
    echo "🛑 Shutting down services..."
    kill $MCP_PID $STREAMLIT_PID 2>/dev/null || true
    exit 0
}
trap cleanup EXIT INT TERM

# Start MCP Server in background
echo "🔧 Starting MCP Server on port 8051..."
python mcp_server.py &
MCP_PID=$!

# Wait a moment for server to start
sleep 3

# Start Streamlit Client
echo "🌐 Starting Streamlit Client on port 8502..."
streamlit run streamlit_client.py --server.port 8502 &
STREAMLIT_PID=$!

echo "✅ System started successfully!"
echo "   🔗 Web Interface: http://localhost:8502"
echo "   🔧 MCP Server: http://localhost:8051"
echo "   ⏹️  Press Ctrl+C to stop both services"

# Wait for processes
wait