# Project Structure

```
MCP-Enterprise-Agent/
├── 📁 data/                    # Data files (future)
│   └── 📊 apparel_inventory.json  # Product database with images
├── 🔧 mcp_server.py           # FastMCP server with commerce tools
├── 🌐 streamlit_client.py     # Web interface client
│
├── ⚙️ requirements.txt        # Python dependencies
├── 🔐 .env.example           # Environment template
├── 🚫 .gitignore             # Git ignore rules
│
├── 🚀 start_commerce_system.sh  # Complete system startup
├── 🔧 start_server.sh           # MCP server only
├── 🌐 start_client.sh           # Streamlit client only
├── 🎭 demo.sh                   # Quick demo script
│
├── 📖 README.md              # Main documentation
├── ⚖️ LICENSE               # MIT license
└── 📋 STRUCTURE.md          # This file
```

## Key Components

### Server (`mcp_server.py`)
- **FastMCP Architecture**: Modern MCP implementation with SSE transport
- **Commerce Tools**: 4 core tools for e-commerce operations
- **OpenAI Integration**: GPT-4 for intelligent search and filtering
- **Data Processing**: Pandas + SQL for inventory queries

### Client (`streamlit_client.py`)
- **Web Interface**: Modern Streamlit-based UI
- **User Management**: Customer info capture and injection
- **Visual Enhancement**: Product images and enhanced styling
- **Real-time Communication**: SSE connection to MCP server

### Data Layer
- **JSON Inventory**: 26 products with complete metadata + images
- **CSV Orders**: Transaction history and BNPL configurations
- **Excel Tracking**: Price monitoring data

### 🔄 Future Enhancements
- Docker containerization
- Database integration (PostgreSQL/MongoDB)
- Authentication system
- API rate limiting
- Logging and monitoring
- Unit and integration tests
- Production deployment guides