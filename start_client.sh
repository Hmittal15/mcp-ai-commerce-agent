#!/bin/bash

# Streamlit Client Startup Script

set -e

echo "🌐 Starting Streamlit Commerce Client..."

# Activate virtual environment
if [ -d "mcp" ]; then
    source mcp/bin/activate
else
    echo "❌ Virtual environment 'mcp' not found. Please run setup first."
    exit 1
fi

# Load environment variables
if [ -f ".env" ]; then
    export $(cat .env | xargs)
fi

# Start Streamlit Client
echo "   🔗 Web interface available at http://localhost:${STREAMLIT_SERVER_PORT:-8502}"
streamlit run streamlit_client.py --server.port ${STREAMLIT_SERVER_PORT:-8502}