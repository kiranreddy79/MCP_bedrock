"""
Health Check Routes
===================
"""
from flask import Blueprint, jsonify
import os

health_bp = Blueprint('health', __name__)

@health_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'bedrock-server',
        'version': '1.0.0'
    })

@health_bp.route('/ready', methods=['GET'])
def readiness_check():
    """Readiness check."""
    # Check Q CLI
    q_cli_path = os.getenv('Q_CLI_PATH', '/usr/local/bin/q')
    q_cli_ready = os.path.exists(q_cli_path)
    
    if q_cli_ready:
        return jsonify({'status': 'ready'})
    else:
        return jsonify({'status': 'not ready', 'reason': 'Q CLI not found'}), 503