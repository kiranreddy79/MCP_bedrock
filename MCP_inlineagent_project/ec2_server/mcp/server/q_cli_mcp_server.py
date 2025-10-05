"""
Q CLI MCP Server
================
MCP server that exposes Q CLI functionality to Bedrock agents.
"""

import os
import sys
import subprocess
import re
import json
import logging
from typing import Any, Sequence
from dotenv import load_dotenv

from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource

load_dotenv()

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger("q-cli-mcp-server")

# Configuration
Q_CLI_PATH = os.getenv("Q_CLI_PATH", "/usr/local/bin/q")
Q_CLI_TIMEOUT = int(os.getenv("Q_CLI_TIMEOUT", "60"))
MAX_OUTPUT_LENGTH = int(os.getenv("MAX_OUTPUT_LENGTH", "50000"))

ANSI_RE = re.compile(r'\x1b\[[0-9;]*[A-Za-z]')

server = Server("q-cli-mcp-server")


def sanitize_prompt(prompt: str) -> str:
    """Sanitize user input."""
    sanitized = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]', '', prompt)
    sanitized = ' '.join(sanitized.split())
    
    max_length = 5000
    if len(sanitized) > max_length:
        logger.warning(f"Prompt truncated from {len(sanitized)} to {max_length}")
        sanitized = sanitized[:max_length]
    
    return sanitized


def validate_q_cli() -> bool:
    """Check if Q CLI exists."""
    return os.path.isfile(Q_CLI_PATH) and os.access(Q_CLI_PATH, os.X_OK)


def clean_output(raw: str) -> str:
    """Clean and truncate output."""
    cleaned = ANSI_RE.sub('', raw).strip()
    
    if len(cleaned) > MAX_OUTPUT_LENGTH:
        logger.warning(f"Output truncated from {len(cleaned)} to {MAX_OUTPUT_LENGTH}")
        cleaned = cleaned[:MAX_OUTPUT_LENGTH] + "\n\n[Output truncated]"
    
    return cleaned


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    """List available tools."""
    logger.info("Listing tools")
    
    return [
        Tool(
            name="execute_q_cli",
            description="Execute Amazon Q CLI with natural language instructions for AWS operations.",
            inputSchema={
                "type": "object",
                "properties": {
                    "instruction": {
                        "type": "string",
                        "description": "Natural language instruction for Q CLI"
                    }
                },
                "required": ["instruction"]
            }
        ),
        Tool(
            name="get_q_cli_info",
            description="Get Q CLI installation information.",
            inputSchema={"type": "object", "properties": {}, "required": []}
        ),
        Tool(
            name="check_aws_credentials",
            description="Check AWS credentials status.",
            inputSchema={"type": "object", "properties": {}, "required": []}
        )
    ]


@server.call_tool()
async def handle_call_tool(
    name: str,
    arguments: dict[str, Any]
) -> Sequence[TextContent | ImageContent | EmbeddedResource]:
    """Handle tool execution."""
    logger.info(f"Tool called: {name}")
    
    try:
        if name == "execute_q_cli":
            return await execute_q_cli(arguments)
        elif name == "get_q_cli_info":
            return await get_q_cli_info()
        elif name == "check_aws_credentials":
            return await check_aws_credentials()
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    except Exception as e:
        logger.exception("Tool execution failed")
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def execute_q_cli(arguments: dict[str, Any]) -> Sequence[TextContent]:
    """Execute Q CLI command."""
    instruction = arguments.get("instruction", "")
    
    if not instruction:
        return [TextContent(type="text", text="Error: No instruction provided")]
    
    if not validate_q_cli():
        return [TextContent(type="text", text=f"Error: Q CLI not found at {Q_CLI_PATH}")]
    
    sanitized = sanitize_prompt(instruction)
    logger.info(f"Executing Q CLI: {sanitized[:100]}...")
    
    cmd = [Q_CLI_PATH, "chat", "--no-interactive", "--trust-all-tools", sanitized]
    
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=Q_CLI_TIMEOUT,
            env=os.environ.copy()
        )
        
        output = proc.stdout if proc.stdout else proc.stderr
        cleaned = clean_output(output)
        
        if proc.returncode != 0:
            logger.warning(f"Q CLI exit code: {proc.returncode}")
            result = f"Warning (exit {proc.returncode}):\n\n{cleaned}"
        else:
            logger.info("Q CLI executed successfully")
            result = cleaned
        
        return [TextContent(type="text", text=result)]
        
    except subprocess.TimeoutExpired:
        error = f"Timeout after {Q_CLI_TIMEOUT} seconds"
        logger.error(error)
        return [TextContent(type="text", text=error)]
    except Exception as e:
        error = f"Execution failed: {str(e)}"
        logger.exception(error)
        return [TextContent(type="text", text=error)]


async def get_q_cli_info() -> Sequence[TextContent]:
    """Get Q CLI info."""
    logger.info("Getting Q CLI info")
    
    if not validate_q_cli():
        return [TextContent(type="text", text=f"Q CLI not found at {Q_CLI_PATH}")]
    
    try:
        proc = subprocess.run(
            [Q_CLI_PATH, "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        version = clean_output(proc.stdout or proc.stderr)
        
        info = {
            "status": "available",
            "path": Q_CLI_PATH,
            "version": version,
            "timeout": Q_CLI_TIMEOUT,
            "max_output_length": MAX_OUTPUT_LENGTH,
            "aws_region": os.getenv("AWS_REGION", "not set"),
            "aws_profile": os.getenv("AWS_PROFILE", "not set")
        }
        
        return [TextContent(type="text", text=json.dumps(info, indent=2))]
        
    except Exception as e:
        logger.exception("Failed to get Q CLI info")
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def check_aws_credentials() -> Sequence[TextContent]:
    """Check AWS credentials."""
    logger.info("Checking AWS credentials")
    
    try:
        import boto3
        
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        
        info = {
            "status": "configured",
            "account": identity.get("Account"),
            "user_id": identity.get("UserId"),
            "arn": identity.get("Arn"),
            "region": os.getenv("AWS_REGION", boto3.Session().region_name)
        }
        
        return [TextContent(type="text", text=json.dumps(info, indent=2))]
        
    except Exception as e:
        logger.exception("Credential check failed")
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def main():
    """Run MCP server."""
    logger.info("="*60)
    logger.info("Q CLI MCP Server Starting")
    logger.info("="*60)
    logger.info(f"Q CLI: {Q_CLI_PATH}")
    logger.info(f"Timeout: {Q_CLI_TIMEOUT}s")
    logger.info(f"AWS Region: {os.getenv('AWS_REGION', 'not set')}")
    
    if not validate_q_cli():
        logger.error(f"Q CLI not found at {Q_CLI_PATH}!")
    else:
        logger.info("Q CLI found ✓")
    
    async with stdio_server() as (read_stream, write_stream):
        logger.info("MCP Server ready")
        logger.info("="*60)
        
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="q-cli-mcp-server",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={}
                )
            )
        )


if __name__ == "__main__":
    import asyncio
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.exception("Server crashed")
        sys.exit(1)