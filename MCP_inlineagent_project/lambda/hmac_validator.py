"""
HMAC Signature Validator
=========================
Validates HMAC signatures from Teams outgoing webhooks.

Security: Uses constant-time comparison to prevent timing attacks.
"""

import hmac
import hashlib
import base64


def validate_hmac_signature(auth_header: str, payload: str, secret: str) -> bool:
    """
    Validate HMAC signature from Teams webhook.
    
    Args:
        auth_header: Authorization header value (e.g., "HMAC abc123...")
        payload: Request body (string)
        secret: Shared secret from Teams webhook configuration
        
    Returns:
        True if signature is valid, False otherwise
    """
    if not auth_header or not secret:
        print("Missing auth header or secret")
        return False
    
    # Extract signature from header
    # Expected format: "HMAC <base64-encoded-signature>"
    try:
        parts = auth_header.split(' ', 1)
        if len(parts) != 2 or parts[0].upper() != 'HMAC':
            print(f"Invalid auth header format: {auth_header}")
            return False
        
        received_signature = parts[1]
    except Exception as e:
        print(f"Error parsing auth header: {e}")
        return False
    
    # Compute expected signature
    try:
        expected_signature = compute_hmac(payload, secret)
    except Exception as e:
        print(f"Error computing HMAC: {e}")
        return False
    
    # Constant-time comparison to prevent timing attacks
    is_valid = hmac.compare_digest(received_signature, expected_signature)
    
    if not is_valid:
        print(f"HMAC validation failed. Expected: {expected_signature[:20]}...")
    
    return is_valid


def compute_hmac(payload: str, secret: str) -> str:
    """
    Compute HMAC-SHA256 signature.
    
    Args:
        payload: Message to sign
        secret: Shared secret
        
    Returns:
        Base64-encoded HMAC signature
    """
    # Convert to bytes
    message = payload.encode('utf-8')
    key = secret.encode('utf-8')
    
    # Compute HMAC-SHA256
    signature = hmac.new(key, message, hashlib.sha256).digest()
    
    # Encode as base64
    return base64.b64encode(signature).decode('utf-8')


# For testing
if __name__ == "__main__":
    # Test HMAC validation
    test_payload = '{"text":"test message"}'
    test_secret = "my-secret-key"
    
    # Compute signature
    signature = compute_hmac(test_payload, test_secret)
    print(f"Computed signature: {signature}")
    
    # Validate
    auth_header = f"HMAC {signature}"
    is_valid = validate_hmac_signature(auth_header, test_payload, test_secret)
    print(f"Validation result: {is_valid}")
    
    # Test with wrong signature
    wrong_auth = "HMAC wrongsignature=="
    is_valid_wrong = validate_hmac_signature(wrong_auth, test_payload, test_secret)
    print(f"Wrong signature validation: {is_valid_wrong}")