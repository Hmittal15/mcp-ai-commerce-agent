#!/bin/bash

# MCP Commerce Demo Script
# Quick demo with sample interactions

set -e

echo "🎭 MCP Commerce System Demo"
echo "=============================="

# Setup check
if [ ! -d "mcp" ]; then
    echo "Setting up virtual environment..."
    python3 -m venv mcp
    source mcp/bin/activate
    pip install -r requirements.txt
else
    source mcp/bin/activate
fi

# Environment setup
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "⚠️  Please add your OpenAI API key to .env file for full functionality"
fi

echo ""
echo "🚀 Starting demo system..."
echo "   • MCP Server with 4 commerce tools"
echo "   • Visual product search with images"
echo "   • Order placement and BNPL setup"
echo "   • Price tracking capabilities"
echo ""

# Start the full system
./start_commerce_system.sh