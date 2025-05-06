import json
import os
import re
import socket
import sys
import io
import asyncio

""" HTTP response codes """
HTTP_CODES = {
    100: "Continue",
    101: "Switching protocols",
    102: "Processing",
    200: "Ok",
    201: "Created",
    202: "Accepted",
    203: "Non authoritative information",
    204: "No content",
    205: "Reset content",
    206: "Partial content",
    207: "Multi status",
    208: "Already reported",
    226: "Im used",
    300: "Multiple choices",
    301: "Moved permanently",
    302: "Found",
    303: "See other",
    304: "Not modified",
    305: "Use proxy",
    307: "Temporary redirect",
    308: "Permanent redirect",
    400: "Bad request",
    401: "Unauthorized",
    402: "Payment required",
    403: "Forbidden",
    404: "Not found",
    405: "Method not allowed",
    406: "Not acceptable",
    407: "Proxy authentication required",
    408: "Request timeout",
    409: "Conflict",
    410: "Gone",
    411: "Length required",
    412: "Precondition failed",
    413: "Request entity too large",
    414: "Request uri too long",
    415: "Unsupported media type",
    416: "Request range not satisfiable",
    417: "Expectation failed",
    418: "I am a teapot",
    422: "Unprocessable entity",
    423: "Locked",
    424: "Failed dependency",
    426: "Upgrade required",
    428: "Precondition required",
    429: "Too many requests",
    431: "Request header fields too large",
    500: "Internal server error",
    501: "Not implemented",
    502: "Bad gateway",
    503: "Service unavailable",
    504: "Gateway timeout",
    505: "Http version not supported",
    506: "Variant also negotiates",
    507: "Insufficient storage",
    508: "Loop detected",
    510: "Not extended",
    511: "Network authentication required",
}


class HttpServer(object):
    def __init__(self, host="0.0.0.0", port=80):
        """Constructor"""
        self._host = host
        self._port = port
        self._routes = []
        self._connect = None
        self._on_request_handler = None
        self._on_not_found_handler = None
        self._on_error_handler = None
        self._sock = None

    async def start(self):
        """Start server"""
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self._host, self._port))
        self._sock.listen(1)
        self._sock.setblocking(False)
        try:
            while True:
                if self._sock is None:
                    break
                try:
                    self._connect, address = self._sock.accept()
                    self._connect.setblocking(False)
                    request = await self.get_request()
                    if len(request) == 0:
                        self._connect.close()
                        continue
                    if self._on_request_handler:
                        if not await self._on_request_handler(request, address):
                            continue
                    route = self.find_route(request)
                    if route:
                        await route["handler"](
                            {
                                "method": route["method"],
                                "path": route["path"],
                                "headers": route["headers"],
                                "cookies": route["cookies"],
                                "body": route["body"],
                            }
                        )
                    else:
                        await self._route_not_found(
                            {
                                "method": route["method"],
                                "path": route["path"],
                                "headers": route["headers"],
                                "cookies": route["cookies"],
                                "body": route["body"],
                            }
                        )
                except OSError as e:
                    if e.errno == 11:  # EAGAIN
                        await asyncio.sleep(0.1)  # Yield control and retry
                        continue
                    else:
                        raise
                except Exception as e:
                    print(f"Exception occurred: {e}")
                    await self._internal_error(e)
                finally:
                    if self._connect:
                        self._connect.close()
        except asyncio.CancelledError:
            print("Error servidor")
        finally:
            if self._sock:
                self._sock.close()
                self._sock = None
            print("Server stopped")

    async def stop(self):
        """Stop the server"""
        if self._connect:
            self._connect.close()
        if self._sock:
            self._sock.close()
        self._sock = None
        print("Server stop")

    def add_route(self, path, handler, method="GET"):
        """Add new route"""
        self._routes.append({"path": path, "handler": handler, "method": method})

    async def send(self, data):
        """Send data to client"""
        if self._connect is None:
            raise Exception("Can't send response, no connection instance")
        if isinstance(data, str):
            self._connect.sendall(data.encode())
        else:
            self._connect.sendall(data)

    def find_route(self, request):
        """Find route"""
        if not request:
            print("Request is None or empty")
            return None
        lines = request.split("\r\n")
        if not lines or len(lines[0].strip()) == 0:
            print("Request lines are empty")
            return None

        headers, _, remaining = request.partition("\r\n\r\n")
        header_lines = headers.split("\r\n")
        method, path, _ = header_lines[0].split()

        # Leer headers
        cookies = {}
        headers = {}
        for line in header_lines[1:]:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
            if k.strip().lower() == "cookie":
                for cookie in v.split("; "):
                    name, value = cookie.strip().split("=", 1)
                    cookies[name] = value

        for route in self._routes:
            if method != route["method"]:
                continue
            if path == route["path"]:
                return {
                    "path": path,
                    "handler": route["handler"],
                    "method": method,
                    "headers": headers,
                    "cookies": cookies,
                    "body": remaining,
                }
            else:
                match = re.search("^" + route["path"] + "$", path)
                if match:
                    return {
                        "path": path,
                        "handler": route["handler"],
                        "method": method,
                        "headers": headers,
                        "request": request,
                        "cookies": cookies,
                        "body": remaining,
                    }
        print("No matching route found")
        return None

    async def get_request(self, buffer_length=4096):
        """Return request body"""
        data = self._connect.recv(buffer_length)
        return str(data, "utf8")

    def on_request(self, handler):
        """Set request handler"""
        self._on_request_handler = handler

    def on_not_found(self, handler):
        """Set not found handler"""
        self._on_not_found_handler = handler

    def on_error(self, handler):
        """Set error handler"""
        self._on_error_handler = handler

    async def _route_not_found(self, request):
        """Route not found handler"""
        if self._on_not_found_handler:
            await self._on_not_found_handler(request)
        else:
            """ Default not found handler """
            await self.send("HTTP/1.0 404 Not Found\r\n")
            await self.send("Content-Type: text/plain\r\n\r\n")
            await self.send("Not found")

    async def _internal_error(self, error):
        """Internal error handler"""
        if self._on_error_handler:
            await self._on_error_handler(error)
        else:
            """ Default internal error handler """
            if "print_exception" in dir(sys):
                output = io.StringIO()
                sys.print_exception(error, output)
                str_error = output.getvalue()
                output.close()
            else:
                str_error = str(error)
            await self.send("HTTP/1.0 500 Internal Server Error\r\n")
            await self.send("Content-Type: text/plain\r\n\r\n")
            await self.send("Error: " + str_error)
            print(str_error)

    def create_cookie(self, name, value, path="/", domain=None, expires=None):
        """create cookie header"""
        cookie = str(name) + "=" + str(value)
        if path:
            cookie = cookie + "; path=" + path
        if domain:
            cookie = cookie + "; domain=" + domain
        if expires:
            cookie = cookie + "; expires=" + expires

        return {"Set-Cookie": cookie}

    async def send_response(self, response, http_code=200, content_type="text/html", extend_headers=None):
        """send response"""

        if isinstance(response, dict) or isinstance(response, list):
            response = json.dumps(response)
            content_type = "application/json"

        await self.send("HTTP/1.0 " + str(http_code) + " " + HTTP_CODES.get(http_code) + "\r\n")
        await self.send("Content-Type: " + content_type + "\r\n")
        if extend_headers is not None:
            for key, value in extend_headers.items():
                await self.send(f"{key} :{value}\r\n")
        await self.send("\r\n")
        await self.send(response)

    def guess_type(self, filename):
        if filename.endswith(".html"):
            return "text/html"
        elif filename.endswith(".css"):
            return "text/css"
        elif filename.endswith(".js"):
            return "application/javascript"
        elif filename.endswith(".jpg") or filename.endswith(".jpeg"):
            return "image/jpeg"
        elif filename.endswith(".png"):
            return "image/png"
        elif filename.endswith(".ico"):
            return "image/x-icon"
        else:
            return "application/octet-stream"

    def file_exist(self, ruta):
        try:
            return True, os.stat(ruta)[6]
        except OSError:
            return False, None

    async def send_file(self, file_path, gzip=False, cache_control=False):
        """send file"""
        try:
            headers = {}
            headers["Content-Type"] = self.guess_type(file_path)
            info = self.file_exist(file_path + ".gz")

            if gzip and info[0]:
                file_path += ".gz"
                headers["Content-Encoding"] = "gzip"
            else:
                info = self.file_exist(file_path)

            headers["Content-Length"] = info[1]

            if cache_control:
                headers["Cache-Control"] = "public, max-age=31536000, immutable"

            await self.send("HTTP/1.0 " + str(200) + " " + HTTP_CODES.get(200) + "\r\n")

            for key, value in headers.items():
                await self.send(f"{key} :{value}\r\n")

            await self.send("\r\n")

            with open(file_path, "rb") as f:
                while True:
                    chunk = f.read(1024)
                    if not chunk:
                        break
                    self._connect.sendall(chunk)
                    await asyncio.sleep(0)

        except Exception as e:
            print(f"Error sending file: {e}")
            await self.send("HTTP/1.0 500 Internal Server Error\r\n")
