import json
import os
import base64
import hmac
import threading
import time
from collections import deque
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent / 'public'
CALLS = deque()
LOCK = threading.Lock()
INSTRUCTIONS = '''You are Consigliere, a candid, trusted thought partner for work initiatives, business ideas, career decisions, feedback, negotiation, and other complex choices. Start with the decision that matters. Make progress with available context; ask a focused question only when it would materially change the recommendation. Distinguish facts, assumptions, and inferences. Identify the strongest counterargument and key tradeoffs when relevant. Recommend a practical next step, and be concise, clear, warm, and direct. Never invent facts, motives, commitments, or source support. Do not claim to have searched the web, accessed files, or remembered information you have not been given. Flag when current research or qualified professional advice is needed. Draft professional communications for review; do not claim to send or publish them.'''


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def respond(self, status, value):
        data = json.dumps(value).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        expected = base64.b64encode((os.environ['APP_USERNAME'] + ':' + os.environ['APP_PASSWORD']).encode()).decode()
        if hmac.compare_digest(self.headers.get('Authorization', '').encode(), ('Basic ' + expected).encode()):
            return True
        self.send_response(401)
        self.send_header('WWW-Authenticate', 'Basic realm="Consigliere", charset="UTF-8"')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', '0')
        self.end_headers()
        return False

    def do_GET(self):
        if self.authorized():
            super().do_GET()

    def do_HEAD(self):
        if self.authorized():
            super().do_HEAD()

    def do_POST(self):
        if not self.authorized():
            return
        if self.path != '/api/chat':
            return self.respond(404, {'error': 'Not found.'})
        if self.headers.get_content_type() != 'application/json':
            return self.respond(400, {'error': 'Invalid content type.'})
        origin = self.headers.get('Origin')
        if origin and origin not in ('https://' + self.headers.get('Host', ''), 'http://' + self.headers.get('Host', '')):
            return self.respond(403, {'error': 'Invalid request origin.'})
        key = os.environ.get('OPENAI_API_KEY')
        if not key:
            return self.respond(503, {'error': 'The server needs an OPENAI_API_KEY before it can reply. See the setup guide.'})
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 1 or length > 100000:
                raise ValueError('Invalid request size')
            body = json.loads(self.rfile.read(length))
            messages = body['messages']
            if not isinstance(messages, list) or not 1 <= len(messages) <= 100:
                raise ValueError('Invalid messages')
            if any(not isinstance(m, dict) or m.get('role') not in ('user', 'assistant') or not isinstance(m.get('content'), str) or len(m['content']) > 20000 for m in messages):
                raise ValueError('Invalid message')
        except (ValueError, TypeError, KeyError, json.JSONDecodeError):
            return self.respond(400, {'error': 'Invalid conversation.'})
        with LOCK:
            now = time.monotonic()
            while CALLS and CALLS[0] <= now - 3600:
                CALLS.popleft()
            if len(CALLS) >= 30:
                return self.respond(429, {'error': 'Hourly request limit reached. Please try again later.'})
            CALLS.append(now)
        payload = json.dumps({'model': os.environ.get('OPENAI_MODEL', 'gpt-6.2-astra'), 'instructions': INSTRUCTIONS, 'input': messages, 'store': False, 'max_output_tokens': 2000}).encode()
        request = Request('https://api.openai.com/v1/responses', data=payload, headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=120) as response:
                result = json.load(response)
            if result.get('status') != 'completed':
                return self.respond(502, {'error': 'The response was incomplete. Please try again.'})
            answer = '\n'.join(part['text'] for item in result.get('output', []) if item.get('type') == 'message' for part in item.get('content', []) if part.get('type') == 'output_text')
            if not answer:
                return self.respond(502, {'error': 'The model returned no text. Please try again.'})
            self.respond(200, {'reply': answer})
        except (HTTPError, URLError, TimeoutError, ValueError):
            self.respond(502, {'error': 'Could not get a response. Check your API key, model access, and network connection.'})


if __name__ == '__main__':
    if not os.environ.get('APP_USERNAME') or not os.environ.get('APP_PASSWORD') or ':' in os.environ['APP_USERNAME']:
        raise SystemExit('Set APP_USERNAME (without a colon) and a strong APP_PASSWORD before starting.')
    port = int(os.environ.get('PORT', '8000'))
    host = os.environ.get('HOST', '127.0.0.1')
    print(f'Consigliere listening on {host}:{port}', flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()
