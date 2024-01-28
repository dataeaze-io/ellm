import http.server
import socketserver
import os

# Define a custom request handler that disables directory listing
class NoDirListingHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def list_directory(self, path):
        self.send_error(403, "Forbidden")
        return None

    def translate_path(self, path):
        # Allow access only to files within the /tmp directory
        if path.startswith('/tmp/'):
            full_path = os.path.abspath(os.path.join('.', path))
            if os.path.exists(full_path) and os.path.isfile(full_path):
                return full_path
        self.send_error(403, "Forbidden")
        return None

# Specify the port you want to use
port = 8000

# Create a socket server with the custom request handler
with socketserver.TCPServer(("", port), NoDirListingHTTPRequestHandler) as httpd:
    print(f"Serving on port {port} from /tmp")
    
    # Start the server
    httpd.serve_forever()
