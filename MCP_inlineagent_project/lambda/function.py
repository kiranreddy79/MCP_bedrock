"""
AWS Lambda Function - Teams Webhook Handler
===========================================
Receives Teams outgoing webhook, validates HMAC, forwards to EC2.

Author: AIChatOps Team
Version: 1.0.0
"""

import json
import os
import urllib.request
import urllib.error
from typing import Dict, Any

# Import local modules
from hmac_validator import validate_hmac_signature
from teams_formatter import format_teams_response, format_error_response

# Configuration from environment variables
TEAMS_WEBHOOK_SECRET = os.environ.get('TEAMS_WEBHOOK_SECRET', '')
EC2_ENDPOINT = os.environ.get('EC2_ENDPOINT', 'http://10.0.1.50:5000')
EC2_API_KEY = os.environ.get('EC2_API_KEY', '')

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for Teams webhook.
    
    Args:
        event: Lambda event from Function URL
        context: Lambda context
        
    Returns:
        HTTP response for Teams
    """
    print(f"Event received: {json.dumps(event, default=str)}")
    
    try:
        # Extract request details
        body = event.get('body', '{}')
        headers = event.get('headers', {})
        
        # Parse body
        if event.get('isBase64Encoded', False):
            import base64
            body = base64.b64decode(body).decode('utf-8')
        
        payload = json.loads(body) if isinstance(body, str) else body
        
        # Validate HMAC signature
        auth_header = headers.get('authorization', headers.get('Authorization', ''))
        
        if not validate_hmac_signature(auth_header, body, TEAMS_WEBHOOK_SECRET):
            print("HMAC validation failed")
            return format_error_response(401, "Unauthorized - Invalid signature")
        
        print("HMAC validation successful")
        
        # Extract query from Teams message
        user_query = extract_query_from_teams(payload)
        
        if not user_query:
            return format_error_response(400, "No query found in message")
        
        print(f"User query: {user_query}")
        
        # Forward to EC2 server
        ec2_response = forward_to_ec2(user_query, payload)
        
        # Format response for Teams
        return format_teams_response(ec2_response)
        
    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")
        return format_error_response(400, "Invalid JSON payload")
    
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return format_error_response(500, "Internal server error")


def extract_query_from_teams(payload: Dict[str, Any]) -> str:
    """
    Extract user query from Teams webhook payload.
    
    Args:
        payload: Teams webhook payload
        
    Returns:
        Extracted query string
    """
    # Teams payload structure
    text = payload.get('text', '')
    
    # Remove @mention if present
    # Teams format: "@BotName query text here"
    if text.startswith('<at>'):
        # Remove <at>BotName</at> tags
        import re
        text = re.sub(r'<at>.*?</at>', '', text).strip()
    
    return text.strip()


def forward_to_ec2(query: str, teams_payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Forward query to EC2 server.
    
    Args:
        query: User query
        teams_payload: Original Teams payload (for metadata)
        
    Returns:
        Response from EC2 server
    """
    # Prepare payload for EC2
    ec2_payload = {
        'query': query,
        'user': teams_payload.get('from', {}).get('name', 'Unknown'),
        'channel_id': teams_payload.get('channelId', ''),
        'conversation_id': teams_payload.get('conversation', {}).get('id', ''),
    }
    
    # Create request
    url = f"{EC2_ENDPOINT}/bedrock-query"
    headers = {
        'Content-Type': 'application/json',
        'X-API-Key': EC2_API_KEY,
        'User-Agent': 'Lambda-Teams-Webhook/1.0'
    }
    
    data = json.dumps(ec2_payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method='POST')
    
    try:
        print(f"Forwarding to EC2: {url}")
        
        with urllib.request.urlopen(req, timeout=30) as response:
            response_data = response.read().decode('utf-8')
            result = json.loads(response_data)
            
            print(f"EC2 response status: {response.status}")
            return result
            
    except urllib.error.HTTPError as e:
        print(f"EC2 HTTP error: {e.code} - {e.reason}")
        error_body = e.read().decode('utf-8') if e.fp else ''
        print(f"Error body: {error_body}")
        
        return {
            'status': 'error',
            'error': f"EC2 server error: {e.reason}",
            'details': error_body
        }
    
    except urllib.error.URLError as e:
        print(f"EC2 connection error: {e.reason}")
        return {
            'status': 'error',
            'error': "Unable to reach processing server. Please try again later."
        }
    
    except Exception as e:
        print(f"Unexpected error calling EC2: {e}")
        return {
            'status': 'error',
            'error': "An unexpected error occurred. Please try again."
        }


# For local testing
if __name__ == "__main__":
    # Test event
    test_event = {
        'body': json.dumps({
            'text': 'List all EC2 instances in us-east-1',
            'from': {'name': 'Test User'},
            'channelId': 'test-channel'
        }),
        'headers': {
            'Authorization': 'HMAC test-signature'
        }
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(result, indent=2))