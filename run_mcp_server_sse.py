#!/usr/bin/env python
# coding: utf-8
"""
MCP Server with SSE transport support
Run this script to start the OpenManus MCP server with SSE transport.
"""
import argparse
import asyncio
import logging
import sys
from contextlib import asynccontextmanager
from typing import Any, Dict

from anyio.streams.text import TextSendStream
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from mcp.server.sse import SseServerTransport
from mcp.server.stdio import stdio_server
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from app.logger import logger
from app.mcp.server import MCPServer


# Global server instance
mcp_server: MCPServer = None


@asynccontextmanager
async def server_lifespan(app: FastAPI):
    """Manage server lifespan"""
    global mcp_server

    # Register all tools on startup
    logger.info("Initializing MCP Server...")
    mcp_server = MCPServer()
    mcp_server.register_all_tools()

    logger.info(f"MCP Server started with {len(mcp_server.tools)} tools")

    yield

    # Cleanup on shutdown
    if mcp_server:
        await mcp_server.cleanup()
        logger.info("MCP Server cleaned up")


# Create FastAPI app
app = FastAPI(
    title="OpenManus MCP Server",
    description="Model Context Protocol server with SSE transport",
    version="1.0.0",
    lifespan=server_lifespan,
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "OpenManus MCP Server",
        "version": "1.0.0",
        "transport": "SSE",
        "tools": list(mcp_server.tools.keys()) if mcp_server else [],
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "tools": len(mcp_server.tools) if mcp_server else 0}


@app.get("/sse")
async def handle_sse(request: Request):
    """
    SSE endpoint for MCP communication
    This is the main entry point for MCP clients using SSE transport
    """
    if not mcp_server:
        return {"error": "Server not initialized"}, 500

    logger.info("New SSE connection established")

    # Create SSE transport
    async def handle_sse_stream(read_stream, write_stream):
        """Handle SSE stream communication"""
        # Use MCP server's stdio handler
        async with stdio_server() as (read_stream_stdio, write_stream_stdio):
            # Proxy between SSE and stdio
            async def forward_to_sse():
                async for data in read_stream_stdio:
                    await write_stream.send(data)

            async def forward_to_stdio():
                async for data in read_stream:
                    await write_stream_stdio.send(data)

            # Run both forwarding tasks
            await asyncio.gather(forward_to_sse(), forward_to_stdio())

    # Create SSE server transport
    sse_transport = SseServerTransport("/messages")

    # Handle the SSE connection
    async with sse_transport.connect_sse(
        request.scope, request.receive, request._send
    ) as (read_stream, write_stream):
        await handle_sse_stream(read_stream, write_stream)


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="OpenManus MCP Server with SSE transport"
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind to (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to bind to (default: 8000)",
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Log level (default: INFO)",
    )
    return parser.parse_args()


def main():
    """Main entry point"""
    args = parse_args()

    # Configure logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        handlers=[logging.StreamHandler(sys.stderr)],
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    import uvicorn

    logger.info(f"Starting SSE MCP server on {args.host}:{args.port}")

    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        log_level=args.log_level.lower(),
        access_log=True,
    )


if __name__ == "__main__":
    main()
