"""
Agent Configuration
===================
"""
import os
from pathlib import Path
from mcp import StdioServerParameters

def get_agent_config():
    """Get agent configuration."""
    return {
        'model_id': os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-5-sonnet-20241022-v2:0'),
        'agent_name': os.getenv('AGENT_NAME', 'AWS-Operations-Agent'),
        'instruction': os.getenv('AGENT_INSTRUCTION', """You are an AI assistant specialized in AWS operations.""")
    }

def get_mcp_params():
    """Get MCP server parameters."""
    base_dir = Path(__file__).parent.parent
    mcp_server_path = base_dir / 'mcp' / 'server' / 'q_cli_mcp_server.py'
    venv_python = base_dir / 'venv' / 'bin' / 'python'
    
    return StdioServerParameters(
        command=str(venv_python) if venv_python.exists() else "python3",
        args=[str(mcp_server_path)],
        env={
            "AWS_PROFILE": os.getenv("AWS_PROFILE", "default"),
            "AWS_REGION": os.getenv("AWS_REGION", "us-east-1"),
            "Q_CLI_PATH": os.getenv("Q_CLI_PATH", "/usr/local/bin/q"),
            "Q_CLI_TIMEOUT": os.getenv("Q_CLI_TIMEOUT", "60"),
            "MAX_OUTPUT_LENGTH": os.getenv("MAX_OUTPUT_LENGTH", "50000"),
            "LOG_LEVEL": os.getenv("LOG_LEVEL", "INFO"),
            "PYTHONUNBUFFERED": "1",
        }
    )