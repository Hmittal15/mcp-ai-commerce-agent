#!/usr/bin/env python3
"""
Streamlit Client for Commerce Agent
A modern web interface that connects to the MCP server via STDIO transport.
"""

import streamlit as st
import asyncio
import json
import logging
from pathlib import Path
import os

# load environment variables from .env file if present
from dotenv import load_dotenv
load_dotenv()

from mcp import ClientSession
from mcp.client.sse import sse_client
from openai import AsyncOpenAI

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Commerce Agent",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    .product-card {
        background: white;
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
        box-shadow: 0 2px 6px rgba(0,0,0,0.1);
    }
    
    .product-title {
        font-size: 1.2em;
        font-weight: bold;
        color: #333;
        margin-bottom: 0.5rem;
    }
    
    .product-price {
        font-size: 1.1em;
        font-weight: bold;
        color: #28a745;
        margin: 0.5rem 0;
    }
    
    .chat-message {
        background: #f1f3f4;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border-left: 4px solid #4285f4;
        color: #333;
    }
    
    .chat-response {
        background: #e8f0fe;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border-left: 4px solid #34a853;
        color: #333;
    }
</style>
""", unsafe_allow_html=True)

class MCPCommerceClient:
    """Simple client for communicating with MCP Commerce Server"""
    
    def __init__(self):
        self.session = None
        self.openai_client = None
        self.available_tools = []
        self.transport = None
        self.initialize_openai()
    
    def initialize_openai(self):
        """Initialize OpenAI client"""
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                self.openai_client = AsyncOpenAI(api_key=api_key)
                logger.info("OpenAI client initialized")
            else:
                logger.warning("OPENAI_API_KEY not found - direct tool access only")
                self.openai_client = None
        except Exception as e:
            logger.error(f"OpenAI initialization failed: {e}")
            self.openai_client = None
    
    async def connect_to_server(self):
        """Connect to MCP server via SSE"""
        try:
            if self.available_tools:  # Check if already connected
                return True
            
            # Connect to SSE server endpoint  
            server_url = "http://localhost:8051/sse"
            logger.info(f"Connecting to MCP server at {server_url}")
            
            # Use proper context manager pattern for SSE connection
            async with sse_client(url=server_url) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    
                    # Get tools
                    tools_result = await session.list_tools()
                    self.available_tools = tools_result.tools if tools_result else []
                    
                    # Store session temporarily for this connection test
                    self.session = session
                    
                    logger.info(f"Connected with {len(self.available_tools)} tools")
                    return True
                
        except Exception as e:
            logger.error(f"SSE Connection failed: {e}")
            self.available_tools = []
            return False
    
    async def call_tool(self, tool_name: str, arguments: dict) -> dict:
        """Call a tool on the MCP server"""
        try:
            server_url = "http://localhost:8051/sse"
            
            # Use proper context manager pattern for each tool call
            async with sse_client(url=server_url) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    
                    result = await session.call_tool(tool_name, arguments)
                    
                    if result.content and len(result.content) > 0:
                        text_content = result.content[0].text
                        try:
                            return json.loads(text_content)
                        except json.JSONDecodeError:
                            return {"result": text_content, "success": True}
                    
                    return {"error": "No response", "success": False}
            
        except Exception as e:
            logger.error(f"Tool call failed: {e}")
            return {"error": str(e), "success": False}
    
    async def chat_with_ai(self, message: str, context: list = None) -> str:
        """Chat with AI using available tools"""
        try:
            if not self.openai_client:
                return "OpenAI API key not configured. Using direct tool access only."
            
            # Get available tools first
            await self.connect_to_server()
            
            # Prepare tools for OpenAI
            openai_tools = []
            for tool in self.available_tools:
                openai_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema
                    }
                })
            
            # Debug: Print available tools
            print(f"🛠️  Available tools for OpenAI: {len(openai_tools)}")
            for tool in openai_tools:
                print(f"   • {tool['function']['name']}: {tool['function']['description']}")
            
            messages = [
                {
                    "role": "system",
                    "content": "You are a helpful commerce assistant for an apparel store. When users want to search for, find, look for, or browse products (like jeans, shirts, dresses, shoes, etc.), ALWAYS use the search_inventory tool. For orders, use place_order. For payment plans, use setup_bnpl. For price monitoring, use setup_price_tracking. Always use the appropriate tools to help users."
                }
            ]
            
            if context:
                messages.extend(context)
            
            messages.append({"role": "user", "content": message})
            
            # Call OpenAI
            response = await self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                tools=openai_tools if openai_tools else None,
                tool_choice="auto" if openai_tools else None,
                timeout=30.0
            )
            
            response_message = response.choices[0].message
            
            # Debug: Check if tool calls were made
            print(f"🔍 Tool calls made: {bool(response_message.tool_calls)}")
            if response_message.tool_calls:
                for tool_call in response_message.tool_calls:
                    print(f"   📞 Calling: {tool_call.function.name} with args: {tool_call.function.arguments}")
            
            # Handle tool calls
            if response_message.tool_calls:
                messages.append(response_message)
                
                for tool_call in response_message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_args = json.loads(tool_call.function.arguments)
                    
                    # Add customer details if needed
                    if tool_name in ["setup_bnpl", "setup_price_tracking", "place_order"]:
                        if "customer_details" not in tool_args:
                            tool_args["customer_details"] = st.session_state.user
                    
                    # Execute tool
                    tool_result = await self.call_tool(tool_name, tool_args)
                    
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(tool_result)
                    })
                
                # Get final response
                final_response = await self.openai_client.chat.completions.create(
                    model="gpt-4",
                    messages=messages,
                    timeout=30.0
                )
                
                return final_response.choices[0].message.content
            
            return response_message.content
            
        except Exception as e:
            logger.error(f"Chat failed: {e}")
            return f"Error: {str(e)}. You can use the search box below to find products directly."
    
    async def close(self):
        """Close connection"""
        if self.session:
            try:
                await self.session.close()
            except:
                pass
            self.session = None
            
        if self.transport:
            try:
                await self.transport.__aexit__(None, None, None)
            except:
                pass
            self.transport = None

# Initialize client
if 'mcp_client' not in st.session_state:
    st.session_state.mcp_client = MCPCommerceClient()

if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if "user" not in st.session_state:
    st.session_state.user = {"name": "", "email": ""}

def display_product_card(product: dict):
    """Display a product in a card format"""
    with st.container():
        # Create a two-column layout for image and details
        col1, col2 = st.columns([1, 2])
        
        with col1:
            # Display product image if available
            if product.get('image'):
                st.image(product['image'], width=150, caption=product.get('name', 'Product'))
            else:
                st.markdown('<div style="width:150px;height:150px;background:#f0f0f0;border-radius:8px;display:flex;align-items:center;justify-content:center;"><span>No Image</span></div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="product-card">
                <div class="product-title">{product.get('name', 'Unknown Product')}</div>
                <div class="product-price">${product.get('price', 0):.2f}</div>
                <p><strong>Category:</strong> {product.get('category', 'N/A')}</p>
                <p><strong>Brand:</strong> {product.get('brand', 'N/A')}</p>
                <p><strong>Stock:</strong> {product.get('stock', 0)} units</p>
                <p><strong>Description:</strong> {product.get('description', 'No description available')}</p>
                <p><strong>ID:</strong> {product.get('item_id', 'N/A')}</p>
            </div>
            """, unsafe_allow_html=True)

def display_message(message: str, is_user: bool = True):
    """Display a chat message"""
    css_class = "chat-message" if is_user else "chat-response"
    icon = "🧑" if is_user else "🤖"
    
    st.markdown(f"""
    <div class="{css_class}">
        {icon} <strong style="color: #333;">{'You' if is_user else 'Assistant'}:</strong><br>
        <span style="color: #333;">{message}</span>
    </div>
    """, unsafe_allow_html=True)

def run_async_function(coro):
    """Run async function in Streamlit"""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # We're in a running event loop, create a new one for the coroutine
            import nest_asyncio
            nest_asyncio.apply()
            return loop.run_until_complete(coro)
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        # No event loop, create a new one
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()

def main():
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🛍️ Commerce Agent</h1>
        <p>Your AI-powered shopping assistant with MCP integration</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        # User Info section
        st.title("👤 User Info")
        st.session_state.user["name"] = st.text_input("Name", st.session_state.user["name"])
        st.session_state.user["email"] = st.text_input("Email", st.session_state.user["email"])
        
        st.divider()
        
        # Quick search
        st.subheader("🔍 Quick Search")
        query = st.text_input("Search products:", placeholder="blue shirt, dresses, etc.")
        
        if st.button("Search") and query:
            with st.spinner("Searching..."):
                try:
                    result = run_async_function(
                        st.session_state.mcp_client.call_tool(
                            "search_inventory", 
                            {"user_query": query}
                        )
                    )
                    
                    if result.get("success"):
                        st.success(f"Found {result.get('count', 0)} products")
                        for product in result.get("results", [])[:3]:  # Show top 3
                            st.write(f"**{product.get('name')}** - ${product.get('price')}")
                    else:
                        st.error(f"Search failed: {result.get('error')}")
                        
                except Exception as e:
                    st.error(f"Search error: {e}")
        
        st.divider()
        st.markdown("💬 **Use the chat** for complex requests like ordering, BNPL setup, and price tracking!")
    
    # Main content area - Chat Interface
    st.header("💬 Chat Interface")
    
    # Chat history
    chat_container = st.container()
    with chat_container:
        for entry in st.session_state.chat_history:
            display_message(entry['message'], entry['is_user'])
    
    # Chat input
    user_message = st.chat_input("Ask me anything about products, orders, or payments...")
    
    if user_message:
        # Add user message to history
        st.session_state.chat_history.append({
            'message': user_message,
            'is_user': True
        })
        
        # Get AI response
        with st.spinner("🤖 Thinking..."):
            try:
                # Convert chat history to context
                context = []
                for entry in st.session_state.chat_history[-10:]:  # Last 10 messages
                    role = "user" if entry['is_user'] else "assistant"
                    context.append({"role": role, "content": entry['message']})
                
                response = run_async_function(
                    st.session_state.mcp_client.chat_with_ai(user_message, context[:-1])
                )
                
                # Add response to history
                st.session_state.chat_history.append({
                    'message': response,
                    'is_user': False
                })
                
                # Rerun to show new messages
                st.rerun()
                
            except Exception as e:
                st.error(f"Chat error: {e}")

    # Footer
    st.divider()
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 1rem;">
        🛍️ Commerce Agent powered by MCP (Model Context Protocol) | 
        Built with Streamlit & OpenAI
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()