"""Typing on a phone instead of the remote: a one-page form the box serves on your home
network, opened by scanning a QR code on the TV.

The page's address has a random part, so only someone who can see the TV can open it, and it
stops working when the screen showing the code closes. What's sent goes to a function the
screen gives, which says whether it was accepted.
"""

import html
import secrets
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import xbmc

from resources.lib.kodi import log

MAX_LENGTH = 4096  # a TMDB Read Access Token is about 250 characters


class PhoneForm:
    """heading and hint: what the page asks for. receive(text) -> (accepted, message), called
    on the server's thread; message is shown on the phone."""

    def __init__(self, heading, hint, receive):
        self.heading = heading
        self.hint = hint
        self.receive = receive
        self._path = "/" + secrets.token_urlsafe(12)
        self._server = None

    def start(self):
        """Starts serving. Returns the page's address, or "" if the box has no network address."""
        address = xbmc.getIPAddress()
        if not address or address.startswith("127."):
            return ""
        form = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path != form._path:
                    self._answer(404, "Not here")
                    return
                self._answer(200, form._page())

            def do_POST(self):
                if self.path != form._path:
                    self._answer(404, "Not here")
                    return
                length = min(int(self.headers.get("Content-Length") or 0), MAX_LENGTH)
                fields = urllib.parse.parse_qs(self.rfile.read(length).decode("utf-8", "replace"))
                text = (fields.get("text") or [""])[0].strip()
                accepted, message = form.receive(text) if text else (False, "Nothing was entered.")
                self._answer(200, form._page(message, accepted))

            def _answer(self, status, body):
                data = body.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass  # not every request in kodi.log

        try:
            self._server = ThreadingHTTPServer(("0.0.0.0", 0), Handler)
        except OSError as error:
            log(f"Couldn't start the phone page: {error}", xbmc.LOGWARNING)
            return ""
        self._server.daemon_threads = True
        threading.Thread(target=self._server.serve_forever, name="phone-form", daemon=True).start()
        return f"http://{address}:{self._server.server_address[1]}{self._path}"

    def stop(self):
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def _page(self, message="", accepted=False):
        note = ""
        if message:
            colour = "#7FD3F0" if accepted else "#F2A7A7"
            note = f'<p style="color:{colour}">{html.escape(message)}</p>'
        form = "" if accepted else f'''
<form method="post">
<label for="text">{html.escape(self.hint)}</label>
<textarea id="text" name="text" rows="5" autocapitalize="off" autocorrect="off" spellcheck="false" required></textarea>
<button type="submit">Send to the TV</button>
</form>'''
        return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JellyELEC: {html.escape(self.heading)}</title>
<style>
body{{margin:0;padding:28px 20px;background:#0E1016;color:#F2F2F5;font:17px/1.5 system-ui,sans-serif}}
h1{{font-size:24px;margin:0 0 16px}}
label{{display:block;color:#D5D6DE;margin-bottom:10px}}
textarea{{box-sizing:border-box;width:100%;padding:12px;border-radius:12px;border:2px solid #3A3E4E;
background:#1A1D28;color:#F2F2F5;font:15px/1.4 ui-monospace,monospace}}
button{{margin-top:16px;width:100%;height:52px;border:0;border-radius:12px;background:#00A4DC;
color:#fff;font:600 18px system-ui,sans-serif}}
</style></head>
<body><h1>{html.escape(self.heading)}</h1>{note}{form}</body></html>'''
