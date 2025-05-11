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
        port=80,
        static_path=None,
        gzip=False,
        cache_control=False,
    ):
        self.port = port
        self._routes = []
        self._on_not_found_handler = None
        self._connect = None
        self._gzip = gzip
        self._cache_control = cache_control
        self._static_path = static_path

    async def _send_raw(self, writer, data):
        """Send data to client"""
        if isinstance(data, str):
            await writer.awrite(data.encode())
        else:
            await writer.awrite(data)

    async def _recieve(self, reader, writer):
        """Recieve data from client"""
        self._connect = writer
        request = await reader.read(4096)
        if len(request) == 0:
            await writer.aclose()
            return
        await self._process_route(str(request, "utf8"), writer)

    async def _process_route(self, request, writer):
        """Find route"""

        lines = request.split("\r\n")
        if not lines or len(lines[0].strip()) == 0:
            print("Request lines are empty")
            await writer.aclose()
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
            if method == route["method"] and path == route["path"] or re.search("^" + route["path"] + "$", path):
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

                # Asignar valores por defecto si el handler devuelve None
                if result is None:
                    data, status, content_type, extend_headers = b"", 200, "text/plain", {}
                else:
                    data, status, content_type, extend_headers = result
                await self._send(writer, data, status, content_type, extend_headers)

        if (
            not_found
            and not self._static_path.endswith("/")
            and self._static_path
            and self._file_exist(self._static_path + path)
        ):
            await self._send_file(writer, self._static_path + path)
        elif not_found:
            await self._send(writer, "Not Found", 404)

    def _file_exist(self, ruta):
        try:
            return True, os.stat(ruta)[6]
        except OSError:
            return False, None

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
            headers = {}
            headers["Content-Type"] = self._guess_type(path)
            info = self._file_exist(path + ".gz")

            if self._gzip and info[0]:
                path += ".gz"
                headers["Content-Encoding"] = "gzip"
            else:
                info = self._file_exist(path)

            headers["Content-Length"] = info[1]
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
                    await writer.awrite(chunk)
                await writer.aclose()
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
        await writer.aclose()

    def get(self, path):
        def add_router(func):
            # print argumentos de la funcion
            print(f"POST {func.__name__}")
            self._routes.append({"path": path, "handler": func, "method": "GET"})

        return add_router

    def post(self, path):
        def add_router(func):
            print(f"POST {func}")
            self._routes.append({"path": path, "handler": func, "method": "POST"})

        return add_router

    async def start(self):
        server = await asyncio.start_server(self._recieve, "0.0.0.0", 8080)
        print("Servidor TCP asincrónico escuchando en el puerto 8080")
        await server.wait_closed()


http = HttpServer(
    static_path="/Users/alejo/github/fracttal-mpy/data/www",
    gzip=True,
    cache_control=True,
)


# Ejemplo de uso del decorador
@http.get("/")
async def get_index(_):
    return "", 302, "text/plain", {"Location": "/index.html"}


# Ejemplo de uso del decorador
@http.get("/hola/")
async def get_example(_):
    print("Manejador de ejemplo ejecutado")


# Iniciar loop principal
asyncio.run(http.start())
