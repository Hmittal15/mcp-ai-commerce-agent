#!/bin/bash

# MCP Server Startup Script

set -e

echo "🔧 Starting MCP Commerce Server..."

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

# Start MCP Server
echo "   📡 Server running on http://localhost:${MCP_SERVER_PORT:-8051}"
python mcp_server.py