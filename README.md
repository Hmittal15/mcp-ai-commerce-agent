# MCP Commerce Agent

**An intelligent AI agent that revolutionizes e-commerce through natural language interactions and autonomous shopping assistance.**

Welcome to the next generation of commerce! This system demonstrates how **AI Agents will transform the shopping experience** by combining natural language understanding, intelligent decision-making, and seamless tool integration through the Model Context Protocol (MCP) architecture.

## 🤖 Why AI Agents are the Future of Commerce

Traditional e-commerce relies on manual searching, clicking, and form-filling. **AI Commerce Agents** change this by:

- **Understanding Intent**: "Find me a black dress under $100 for a wedding" → Intelligent search with context
- **Autonomous Actions**: Place orders, setup payments, track prices automatically
- **Personalized Experience**: Learn preferences and suggest relevant products
- **Natural Conversations**: Shop through chat instead of navigation menus
- **Intelligent Assistance**: Proactive recommendations and smart filtering

## 🎯 What is MCP Commerce Agent?

A professional AI agent system that showcases the future of commerce:

- **AI-First Design**: Built around GPT-4 intelligence for human-like shopping conversations
- **Model Context Protocol (MCP)**: Cutting-edge architecture enabling AI agents to use tools autonomously
- **Real-time Intelligence**: FastMCP + SSE transport for instant AI responses
- **Visual Commerce**: Product images and modern UI for enhanced shopping experience
- **Autonomous Shopping**: AI agent can search, order, and manage commerce tasks independently

## 🏗️ System Architecture

```
┌───────────────────┐    SSE/HTTP     ┌─────────────────────┐
│  Streamlit Client │ ◄─────────────► │   FastMCP Server    │
│  (Port 8502)      │                 │   (Port 8051)       │
│                   │                 │                     │
│ • Web Interface   │                 │ • Commerce Tools    │
│ • User Management │                 │ • Data Processing   │
│ • Visual Cards    │                 │ • OpenAI Integration│
└───────────────────┘                 └─────────────────────┘
          │                                    │
          │                                    │
          ▼                                    ▼
┌─────────────────┐                 ┌──────────────────┐
│  Browser UI     │                 │   Data Layer     │
│ • Chat Interface│                 │ • JSON Inventory │
│ • Product Images│                 │ • CSV Orders     │
│ • Form Inputs   │                 │ • Excel Tracking │
└─────────────────┘                 └──────────────────┘
```

## 🚀 Key Features

### Commerce Tools
- **search_inventory**: Natural language product search with image display
- **place_order**: Order placement with customer details validation
- **setup_bnpl**: Buy-now-pay-later payment configuration
- **setup_price_tracking**: Price monitoring and alerts

### Technical Features
- **SSE Transport**: Real-time bidirectional communication
- **OpenAI GPT-4**: Intelligent search filtering and natural language processing
- **User Management**: Customer information capture and injection
- **Responsive UI**: Modern Streamlit interface with custom CSS

## 💻 Usage Examples

### Using the Chat Interface
- "Show me all products"
- "Find blue shirts for men under $50"
- "I want to order item TOP001 for John Doe"
- "Set up BNPL for the leather jacket"

### Adding New Tools

1. Add tool definition to `mcp_server.py` in `setup_tools()` method
2. Add tool implementation method (e.g., `async def _new_tool()`)

## 🎥 Application Demo
[![Demo](Demo.gif)](https://github.com/user-attachments/assets/c8fb4255-8ec9-4848-94b5-a5786094aacf)

## You can find me on <a href="http://www.linkedin.com/in/harshit-mittal-52b292131"> <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/c/ca/LinkedIn_logo_initials.png/768px-LinkedIn_logo_initials.png" width="17" height="17" /></a>