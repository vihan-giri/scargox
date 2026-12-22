from http.server import BaseHTTPRequestHandler, HTTPServer

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        page = "<h1>About</h1>" if self.path == "/about" else "<h1>Hello from Python</h1>"
        self.wfile.write(page.encode())

HTTPServer(("127.0.0.1", 8080), H).serve_forever()
