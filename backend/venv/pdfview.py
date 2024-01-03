import os
from wsgiref.simple_server import make_server
from wsgiref.util import FileWrapper
from urllib.parse import unquote

# Define the directory you want to serve files from
SERVE_DIRECTORY = "/tmp"

class NoDirListingHTTPRequestHandler:

    def __call__(self, environ, start_response):
        # Decode the request path
        request_path = unquote(environ.get('PATH_INFO'))

        print(f"Requested path: {request_path}")  # Debug logging

        # Normalize the requested path to prevent directory traversal attacks
        request_path = os.path.normpath(request_path)

        # Check if path starts with /tmp and strip the /tmp part
        if request_path.startswith('/tmp'):
            request_path = request_path[4:]
        else:
            start_response('403 Forbidden', [('Content-Type', 'text/plain')])
            return [b'Forbidden']

        # Construct the full path to the file
        full_path = os.path.join(SERVE_DIRECTORY, request_path.lstrip('/'))

        print(f"Full path: {full_path}")  # Debug logging

        # Ensure the file is within the serve directory
        if os.path.commonpath([full_path, SERVE_DIRECTORY]) != os.path.normpath(SERVE_DIRECTORY):
            start_response('403 Forbidden', [('Content-Type', 'text/plain')])
            return [b'Forbidden']

        # Check if the file exists and is not a directory
        if os.path.isfile(full_path):
            try:
                # Open the file for reading in binary mode
                file = open(full_path, 'rb')
                # Set the headers to tell the browser to display the PDF inline
                headers = [
                    ('Content-Type', 'application/pdf'),
                    ('Content-Disposition', 'inline; filename="{}"'.format(os.path.basename(full_path)))
                ]
                start_response('200 OK', headers)
                return FileWrapper(file)
            except IOError as e:
                # Log the error
                print(f"Error opening file: {e}")
                start_response('500 Internal Server Error', [('Content-Type', 'text/plain')])
                return [b'Internal Server Error']
        else:
            print(f"File not found or is a directory: {full_path}")  # Debug logging
            # If the file does not exist, return a 404 Not Found response
            start_response('404 Not Found', [('Content-Type', 'text/plain')])
            return [b'Not Found']

# Create a new WSGI application
application = NoDirListingHTTPRequestHandler()
#make_server('', 8000, application).serve_forever()
