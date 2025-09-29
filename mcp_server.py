#!/usr/bin/env python3
"""
MCP Server for Commerce Tools
A proper Model Context Protocol server that provides commerce functionality
via FastMCP with SSE transport.
"""

import asyncio
import json
import logging
import os
import pandas as pd
from pathlib import Path
from typing import Any, Dict, List
import csv
from datetime import datetime
import ast
import re
from pandasql import sqldf

from mcp.server import FastMCP
from mcp.types import (
    TextContent,
)

# load environment variables from .env file if present
from dotenv import load_dotenv
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CommerceToolServer:
    """Commerce MCP Server providing inventory and order management tools"""
    
    def __init__(self):
        self.inventory_df = None
        self.data = []
        self.openai_client = None
        self.setup_openai_client()
        self.load_inventory()
    
    def setup_openai_client(self):
        """Initialize OpenAI client for query processing"""
        try:
            from openai import AsyncOpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                self.openai_client = AsyncOpenAI(api_key=api_key)
                logger.info("OpenAI client initialized for query processing")
            else:
                logger.warning("OPENAI_API_KEY not found - using fallback query processing")
                self.openai_client = None
        except ImportError:
            logger.warning("OpenAI package not found - using fallback query processing")
            self.openai_client = None
        except Exception as e:
            logger.error(f"OpenAI client initialization failed: {e}")
            self.openai_client = None
    
    def load_inventory(self):
        """Load inventory data from JSON file"""
        try:
            inventory_file = Path("data/apparel_inventory.json")

            with open(inventory_file, "r") as f:
                self.data = json.load(f)
            
            # Create DataFrame with proper data type handling
            flattened_data = []
            for item in self.data:
                flattened_item = {}
                for key, value in item.items():
                    if isinstance(value, list):
                        # Convert lists to comma-separated strings for SQL compatibility
                        flattened_item[key] = ",".join(map(str, value)) if value else ""
                    elif isinstance(value, dict):
                        # Convert dicts to JSON strings
                        flattened_item[key] = json.dumps(value)
                    else:
                        flattened_item[key] = value
                flattened_data.append(flattened_item)
            
            self.inventory_df = pd.DataFrame(flattened_data)
            
            # Save as Excel for backup
            excel_file = Path("apparel_inventory.xlsx")
            self.inventory_df.to_excel(excel_file, index=False)
            
            logger.info(f"Loaded {len(self.inventory_df)} inventory items")
        except Exception as e:
            logger.error(f"Error loading inventory: {e}")
            self.inventory_df = pd.DataFrame()
            self.data = []

    async def _search_inventory(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Search inventory implementation with LLM-based SQL query generation"""
        try:
            user_query = args.get("user_query", "")
            
            if self.inventory_df is None or self.inventory_df.empty:
                return {"error": "Inventory not loaded", "results": [], "success": False}
            
            # Extract structured fields from user query using LLM
            extracted_fields = await self._extract_query_fields(user_query)
            
            # Generate SQL query from extracted fields
            sql_query = self._generate_sql_query(extracted_fields)
            
            # Execute SQL query using sqldf
            try:
                # Create a local reference for sqldf to access
                inventory_df = self.inventory_df
                results_df = sqldf(sql_query, locals())
                results = results_df.to_dict(orient="records") if not results_df.empty else []
            except Exception as sql_error:
                logger.error(f"SQL execution failed: {sql_error}")
                return {"error": f"SQL execution failed: {str(sql_error)}", "results": [], "success": False}
            
            # Debug information
            debug_info = {
                "extracted_fields": extracted_fields,
                "sql_query": sql_query,
                "original_query": user_query,
                "rows_returned": len(results)
            }
            
            return {
                "success": True,
                "results": results,
                "count": len(results),
                "query": user_query,
                "debug": debug_info
            }
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return {"error": f"Search failed: {str(e)}", "results": [], "success": False}

    async def _extract_query_fields(self, user_query: str) -> Dict[str, Any]:
        """Extract structured fields from user query using LLM"""
        try:
            if not self.openai_client:
                # Return empty fields if no OpenAI client
                return {"category": None, "price": None, "gender": None}
            
            # Extraction prompt
            extract_prompt = f"""Given the following user query about apparel shopping, extract the following three fields as best as possible:

1. category (e.g. Tops, Bottoms, Outerwear, Accessories, Footwear, Dresses)
2. price (numeric value or range, e.g. 29.99, 30-50)  
3. gender (Men, Women, Unisex)

User query: {user_query}

Return a JSON object with keys: category, price, gender. If a value is not specified, use null. Don't return any other text, explanation, comments, symbols like ```json, etc."""

            # Call OpenAI API
            response = await self.openai_client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": "You are a helpful assistant that extracts structured data from user queries."},
                    {"role": "user", "content": extract_prompt}
                ],
                temperature=0.1,
                max_tokens=150
            )
            
            extracted = response.choices[0].message.content.strip()
            
            # Debug print
            print("Extracted fields:", extracted)
            
            # Parse the JSON response
            try:
                # Try JSON parsing first, then ast if that fails
                fields = json.loads(extracted)
                return fields
            except json.JSONDecodeError:
                try:
                    fields = ast.literal_eval(extracted) 
                    return fields
                except Exception as parse_error:
                    logger.error(f"Could not parse extracted fields: {parse_error}")
                    logger.error(f"Raw extracted content: {extracted}")
                    # Return empty fields so search still works
                    return {"category": None, "price": None, "gender": None}
                return {"error": f"Could not parse extracted fields: {parse_error}", "raw": extracted}
                
        except Exception as e:
            logger.error(f"LLM extraction failed: {e}")
            return {"error": f"LLM extraction failed: {str(e)}"}

    def _generate_sql_query(self, fields: Dict[str, Any]) -> str:
        """Generate SQL query from extracted fields"""
        base_query = "SELECT * FROM inventory_df WHERE 1=1"
        conditions = []
        
        category = fields.get('category')
        price = fields.get('price')
        gender = fields.get('gender')
        
        # Debug: print extracted fields
        print("Generating SQL - Category:", category, "Price:", price, "Gender:", gender)
        
        # Case-insensitive matching for category
        if category and str(category).lower() not in ['null', 'none', '']:
            conditions.append(f"LOWER(category) = '{str(category).lower()}'")
        
        # Case-insensitive matching for gender
        if gender and str(gender).lower() not in ['null', 'none', '']:
            conditions.append(f"LOWER(gender) = '{str(gender).lower()}'")
        
        # Price filtering
        if price and str(price).lower() not in ['null', 'none', '']:
            price_condition = self._generate_price_condition(price)
            if price_condition:
                conditions.append(price_condition)
        
        # Combine all conditions
        if conditions:
            base_query += " AND " + " AND ".join(conditions)
        
        print("Generated SQL:", base_query)
        return base_query
    
    def _generate_price_condition(self, price_filter: Any) -> str:
        """Generate price condition for SQL query"""
        try:
            price_str = str(price_filter).strip()
            
            # Handle range like "30-50" or "30 - 50"
            if '-' in price_str and not price_str.startswith('-'):
                parts = price_str.split('-')
                if len(parts) == 2:
                    try:
                        min_price = float(parts[0].strip())
                        max_price = float(parts[1].strip())
                        return f"price BETWEEN {min_price} AND {max_price}"
                    except ValueError:
                        pass
            
            # Handle single numeric value (less than or equal)
            try:
                max_price = float(price_str)
                return f"price <= {max_price}"
            except ValueError:
                pass
                
        except Exception as e:
            logger.warning(f"Price condition generation error: {e}")
        
        return ""

    async def _place_order(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Place order implementation"""
        try:
            item_id = args.get("item_id")
            customer_details = args.get("customer_details", {})
            quantity = args.get("quantity", 1)
            
            # Find item
            item = next((i for i in self.data if i.get("item_id") == item_id), None)
            if not item:
                return {"error": "Item not found", "success": False}
            
            # Check stock
            current_stock = item.get("stock", 0)
            if current_stock < quantity:
                return {
                    "error": f"Insufficient stock. Available: {current_stock}, Requested: {quantity}",
                    "success": False
                }
            
            # Create order
            order_data = {
                "timestamp": datetime.now().isoformat(),
                "item_id": item_id,
                "item_name": item.get("name", "Unknown"),
                "price": item.get("price", 0),
                "quantity": quantity,
                "total": item.get("price", 0) * quantity,
                "customer_name": customer_details.get("name", "Unknown"),
                "customer_email": customer_details.get("email", "Unknown")
            }
            
            # Save to CSV
            orders_file = Path("data/orders.csv")
            file_exists = orders_file.exists()
            
            with open(orders_file, "a", newline="", encoding="utf-8") as csvfile:
                fieldnames = list(order_data.keys())
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                if not file_exists:
                    writer.writeheader()
                
                writer.writerow(order_data)
            
            # Update stock
            item["stock"] = current_stock - quantity
            
            return {
                "success": True,
                "message": f"Order placed successfully for {quantity} x {item.get('name', 'Unknown')}",
                "order_id": f"ORD_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "total": order_data["total"]
            }
            
        except Exception as e:
            logger.error(f"Order failed: {e}")
            return {"error": f"Order failed: {str(e)}", "success": False}

    async def _setup_bnpl(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Setup BNPL implementation"""
        try:
            item_id = args.get("item_id")
            customer_details = args.get("customer_details", {})
            
            # Find item
            item = next((i for i in self.data if i.get("item_id") == item_id), None)
            if not item:
                return {"error": "Item not found", "success": False}
            
            # Create BNPL record
            bnpl_data = {
                "timestamp": datetime.now().isoformat(),
                "item_id": item_id,
                "item_name": item.get("name", "Unknown"),
                "price": item.get("price", 0),
                "customer_name": customer_details.get("name", "Unknown"),
                "customer_email": customer_details.get("email", "Unknown"),
                "installments": 4,
                "installment_amount": round(item.get("price", 0) / 4, 2)
            }
            
            # Save to CSV
            bnpl_file = Path("data/bnpl_orders.csv")
            file_exists = bnpl_file.exists()
            
            with open(bnpl_file, "a", newline="", encoding="utf-8") as csvfile:
                fieldnames = list(bnpl_data.keys())
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                if not file_exists:
                    writer.writeheader()
                
                writer.writerow(bnpl_data)
            
            return {
                "success": True,
                "message": f"BNPL setup completed for {item.get('name', 'Unknown')}",
                "bnpl_id": f"BNPL_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "installments": bnpl_data["installments"],
                "installment_amount": bnpl_data["installment_amount"]
            }
            
        except Exception as e:
            logger.error(f"BNPL setup failed: {e}")
            return {"error": f"BNPL setup failed: {str(e)}", "success": False}

    async def _setup_price_tracking(self, args: Dict[str, Any]) -> Dict[str, Any]:
        """Setup price tracking implementation"""
        try:
            item_id = args.get("item_id")
            customer_details = args.get("customer_details", {})
            price_to_track = args.get("price_to_track")
            tracking_flag = args.get("tracking_flag", True)
            
            # Find item
            item = next((i for i in self.data if i.get("item_id") == item_id), None)
            if not item:
                return {"error": "Item not found", "success": False}
            
            # Create tracking record
            tracking_data = {
                "timestamp": datetime.now().isoformat(),
                "item_id": item_id,
                "item_name": item.get("name", "Unknown"),
                "current_price": item.get("price", 0),
                "price_to_track": price_to_track,
                "customer_name": customer_details.get("name", "Unknown"),
                "customer_email": customer_details.get("email", "Unknown"),
                "tracking_active": tracking_flag
            }
            
            # Save to CSV
            tracking_file = Path("data/price_tracking.csv")
            file_exists = tracking_file.exists()
            
            with open(tracking_file, "a", newline="", encoding="utf-8") as csvfile:
                fieldnames = list(tracking_data.keys())
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                if not file_exists:
                    writer.writeheader()
                
                writer.writerow(tracking_data)
            
            return {
                "success": True,
                "message": f"Price tracking setup for {item.get('name', 'Unknown')}",
                "tracking_id": f"TRACK_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "current_price": item.get("price", 0),
                "target_price": price_to_track
            }
            
        except Exception as e:
            logger.error(f"Price tracking setup failed: {e}")
            return {"error": f"Price tracking setup failed: {str(e)}", "success": False}

def create_mcp_server():
    """Create and configure FastMCP server with tools"""
    # Create MCP server
    mcp_server = FastMCP(
        name="Apparel Commerce MCP",
        host="0.0.0.0", 
        port=8051,
        stateless_http=True
    )
    
    # Initialize commerce server instance
    commerce_server = CommerceToolServer()
    
    @mcp_server.tool()
    async def search_inventory(user_query: str) -> str:
        """You are a helpful commerce assistant for an apparel store. When users want to search for products, use the search_inventory tool with their exact query as the user_query parameter.
        
        Args:
            user_query: Natural language search query for products (e.g., 'men's jeans under $50', 'blue shirts', 'women's dresses')
        """
        result = await commerce_server._search_inventory({"user_query": user_query})
        return json.dumps(result, indent=2)

    @mcp_server.tool()
    async def place_order(item_id: str, customer_details: dict, quantity: int = 1) -> str:
        """Place an order for a specific item and customer. Checks stock and records the order in a CSV file.
        
        Args:
            item_id: ID of the item to order
            customer_details: Customer information
            quantity: Quantity to order
        """
        result = await commerce_server._place_order({
            "item_id": item_id,
            "customer_details": customer_details,
            "quantity": quantity
        })
        return json.dumps(result, indent=2)

    @mcp_server.tool()
    async def setup_bnpl(item_id: str, customer_details: dict) -> str:
        """Set up a Buy Now Pay Later (BNPL) order for a specific item and customer. Records the BNPL order in a CSV file for tracking.
        
        Args:
            item_id: ID of the item for BNPL
            customer_details: Customer information
        """
        result = await commerce_server._setup_bnpl({
            "item_id": item_id,
            "customer_details": customer_details
        })
        return json.dumps(result, indent=2)

    @mcp_server.tool()
    async def setup_price_tracking(item_id: str, customer_details: dict, price_to_track: float, tracking_flag: bool = True) -> str:
        """Track the price of a specific item for a customer. If the item's price drops to or below the specified value, the customer can be notified. Stores tracking info in a CSV file.
        
        Args:
            item_id: ID of the item to track
            customer_details: Customer information
            price_to_track: Target price to track
            tracking_flag: Enable/disable tracking
        """
        result = await commerce_server._setup_price_tracking({
            "item_id": item_id,
            "customer_details": customer_details,
            "price_to_track": price_to_track,
            "tracking_flag": tracking_flag
        })
        return json.dumps(result, indent=2)
    
    return mcp_server

if __name__ == "__main__":
    logger.info("Starting Apparel Commerce MCP Server...")
    
    mcp = create_mcp_server()
    mcp.run(transport="sse")