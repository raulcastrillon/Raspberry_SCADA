import json
import os
import re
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
    def __init__(
        self,
        host="0.0.0.0",
        port=80,
        static_path=None,
        gzip=True,
        cache_control=True,
    ):
        self.host = host
        self.port = port
        self._routes = []
        self._on_not_found_handler = None
        self._gzip = gzip
        self._cache_control = cache_control
        self._static_path = static_path

    async def _close(self, writer):
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            # Ignore connection errors during close
            pass

    async def _send_raw(self, writer, data):
        """Send data to client"""
        try:
            if isinstance(data, str):
                writer.write(data.encode())
            else:
                writer.write(data)
            await writer.drain()
        except OSError as e:
            # Client disconnected, ignore the error
            print(f"Client disconnected: {e}")
            raise

    async def _recieve(self, reader, writer):
        """Recieve data from client, handling large requests"""
        try:
            request_data = b""
            while True:
                chunk = await reader.read(4096)
                if not chunk:
                    break
                request_data += chunk
                # Check if we have received all headers
                if b"\r\n\r\n" in request_data:
                    headers, _, body = request_data.partition(b"\r\n\r\n")
                    # Look for Content-Length
                    header_lines = headers.decode("utf8").split("\r\n")
                    content_length = 0
                    for line in header_lines:
                        if line.lower().startswith("content-length:"):
                            try:
                                content_length = int(line.split(":", 1)[1].strip())
                            except Exception:
                                content_length = 0
                            break
                    # If Content-Length, read until we have the full body
                    total_body = body
                    while len(total_body) < content_length:
                        more = await reader.read(4096)
                        if not more:
                            break
                        total_body += more
                    request_data = headers + b"\r\n\r\n" + total_body
                    break
            if len(request_data) == 0:
                await self._close(writer)
                return
            await self._process_route(str(request_data, "utf8"), writer)
        except OSError as e:
            # Client disconnected, close connection gracefully
            print(f"Client disconnected during receive: {e}")
            await self._close(writer)

    async def _process_route(self, request, writer):
        """Find route"""
        try:
            lines = request.split("\r\n")
            if not lines or len(lines[0].strip()) == 0:
                print("Request lines are empty")
                await self._close(writer)
                return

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

            not_found = True
            for route in self._routes:
                if method == route["method"] and (path == route["path"] or re.search("^" + route["path"] + "$", path)):
                    not_found = False
                    result = await route["handler"](
                        {
                            "method": route["method"],
                            "path": path,
                            "headers": headers,
                            "cookies": cookies,
                            "body": remaining,
                        }
                    )
                    if isinstance(result, tuple):
                        data, status, content_type, extend_headers = (result + (None, None, None, None))[:4]
                    else:
                        data = result
                        status = 200
                        content_type = None
                        extend_headers = None
                    await self._send(writer, data, status, content_type, extend_headers)
                    break

            if not_found and self._static_path:
                await self._send_file(writer, self._static_path + path)
            elif not_found:
                await self._send(writer, "Not Found", 404)
        except OSError as e:
            # Client disconnected, close connection gracefully
            print(f"Client disconnected during route processing: {e}")
            await self._close(writer)
        except Exception as e:
            # Handle other errors
            print(f"Error processing route: {e}")
            try:
                await self._send(writer, "Internal Server Error", 500)
            except Exception:
                await self._close(writer)

    def _path_info(self, path):
        try:
            return {
                "exist": True,
                "is_dir": bool(os.stat(path)[0] & 0x4000),
                "size": os.stat(path)[6],
            }
        except OSError:
            return {
                "exist": False,
                "is_dir": False,
                "size": None,
            }

    def _guess_type(self, filename):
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

    async def _send_file(self, writer, path):
        try:
            path = path.replace("//", "/")
            headers = {}

            if self._path_info(path)["is_dir"]:
                path += "/index.html"

            if path.endswith("/"):
                path += "index.html"

            headers["Content-Type"] = self._guess_type(path)

            info = self._path_info(path + ".gz")

            if self._gzip and info["exist"]:
                path += ".gz"
                headers["Content-Encoding"] = "gzip"
            else:
                info = self._path_info(path)
                if not info["exist"]:
                    print(f"File not found: {path}")
                    await self._send(writer, "Not Found", 404)
                    return

            headers["Content-Length"] = info["size"]
            if self._cache_control:
                headers["Cache-Control"] = "public, max-age=31536000, immutable"

            await self._send_raw(writer, f"HTTP/1.0 200 {HTTP_CODES.get(200)}\r\n")

            for key, value in headers.items():
                await self._send_raw(writer, f"{key} :{value}\r\n")

            await self._send_raw(writer, "\r\n")

            with open(path, "rb") as f:
                while True:
                    chunk = f.read(1024)
                    if not chunk:
                        break
                    await self._send_raw(writer, chunk)
                await self._close(writer)
        except Exception as e:
            print(f"Error sending file: {e}")
            await self._send(writer, "Internal Server Error", 500)

    async def _send(
        self,
        writer,
        response="",
        http_code=200,
        content_type="text/plain",
        extend_headers=None,
    ):
        """send response"""
        if isinstance(response, dict) or isinstance(response, list):
            response = json.dumps(response)
            content_type = "application/json"

        await self._send_raw(writer, f"HTTP/1.0 {http_code} {HTTP_CODES.get(http_code)}\r\n")
        await self._send_raw(writer, f"Content-Type: {content_type}\r\n")
        if extend_headers is not None:
            for key, value in extend_headers.items():
                await self._send_raw(writer, f"{key} :{value}\r\n")
        await self._send_raw(writer, "\r\n")
        await self._send_raw(writer, response)
        await self._close(writer)

    def redirect(self, path):
        return "", 302, "text/plain", {"Location": path}

    def get(self, path):
        def add_router(func):
            self._routes.append({"path": path, "handler": func, "method": "GET"})

        return add_router

    def post(self, path):
        def add_router(func):
            self._routes.append({"path": path, "handler": func, "method": "POST"})

        return add_router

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

    async def start(self):
        server = await asyncio.start_server(self._recieve, self.host, self.port)
        print("Servidor TCP asincrónico escuchando en el puerto 8080")
        await server.wait_closed()
