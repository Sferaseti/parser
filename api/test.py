"""
Simple test handler to verify Vercel Python runtime
"""

def handler(request):
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json'},
        'body': '{"status": "ok", "message": "Python handler working"}'
    }
