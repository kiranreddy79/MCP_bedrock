"""
Configuration Management
========================
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# AWS Configuration
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
AWS_PROFILE = os.getenv('AWS_PROFILE', 'default')

# Bedrock Configuration
BEDROCK_MODEL_ID = os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-5-sonnet-20241022-v2:0')
AGENT_NAME = os.getenv('AGENT_NAME', 'AWS-Operations-Agent')
AGENT_INSTRUCTION = os.getenv('AGENT_INSTRUCTION', """You are an AI assistant specialized in AWS operations.""")

# Q CLI Configuration
Q_CLI_PATH = os.getenv('Q_CLI_PATH', '/usr/local/bin/q')
Q_CLI_TIMEOUT = int(os.getenv('Q_CLI_TIMEOUT', 60))
MAX_OUTPUT_LENGTH = int(os.getenv('MAX_OUTPUT_LENGTH', 50000))

# Server Configuration
API_KEY = os.getenv('API_KEY', '')
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FORMAT = os.getenv('LOG_FORMAT', 'json')

# MCP Server Path
BASE_DIR = Path(__file__).parent
MCP_SERVER_PATH = BASE_DIR / 'mcp' / 'server' / 'q_cli_mcp_server.py'
VENV_PYTHON = BASE_DIR / 'venv' / 'bin' / 'python'

def validate_config():
    """Validate configuration."""
    errors = []
    if not API_KEY:
        errors.append("API_KEY not set")
    if not os.path.exists(Q_CLI_PATH):
        errors.append(f"Q CLI not found: {Q_CLI_PATH}")
    if not MCP_SERVER_PATH.exists():
        errors.append(f"MCP server not found: {MCP_SERVER_PATH}")
    if errors:
        raise ValueError("Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors))
    return True