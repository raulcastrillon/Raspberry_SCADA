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
        port=8080,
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
        writer.close()
        await writer.wait_closed()

    async def _send_raw(self, writer, data):
        """Send data to client"""
        if isinstance(data, str):
            writer.write(data.encode())
        else:
            writer.write(data)
        await writer.drain()

    async def _recieve(self, reader, writer):
        """Recieve data from client"""
        request = await reader.read(4096)
        if len(request) == 0:
            await self._close(writer)
            return
        await self._process_route(str(request, "utf8"), writer)

    async def _process_route(self, request, writer):
        """Find route"""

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

        if not_found and self._static_path:
            await self._send_file(writer, self._static_path + path)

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
                if path.endswith("/"):
                    path += "index.html"
                else:
                    path += "/index.html"

            headers["Content-Type"] = self._guess_type(path)

            info = self._path_info(path + ".gz")

            if self._gzip and info["exist"]:
                path += ".gz"
                headers["Content-Encoding"] = "gzip"
            else:
                info = self._path_info(path)
                if not info["exist"]:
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

    async def start(self):
        server = await asyncio.start_server(self._recieve, self.host, self.port)
        print("Servidor TCP asincrónico escuchando en el puerto 8080")
        await server.wait_closed()


http = HttpServer(
    static_path="/Users/alejo/github/fracttal-mpy/data/www",
)


def validate_dict(data, schema):
    for key, rule in schema.items():
        if key not in data:
            return False, f"Missing key '{key}'"
        value = data[key]
        expected_type = rule.get("type")
        if expected_type and not isinstance(value, expected_type):
            return False, f"'{key}' is not of the expected type"
        if isinstance(value, str):
            length = len(value)
        elif isinstance(value, list):
            length = len(value)
        else:
            length = value
        if "min" in rule:
            if rule["min"] == 0 and length == 0:
                return True, "Valid data"
            if length < rule["min"]:
                return False, f"'{key}' is less than the allowed minimum"
        if "max" in rule and length > rule["max"]:
            return False, f"'{key}' exceeds the allowed maximum"
        if "regex" in rule:
            pattern = rule["regex"]
            if not re.match(pattern, value):
                return False, f"'{key}' does not match the required pattern"
    return True, "Valid data"


# Ejemplo de uso del decorador
@http.get("/hola")
async def get_example(_):
    print("Manejador de ejemplo ejecutado")


@http.post("/api/user")
async def user_password(request):
    data = json.loads(request["body"])
    if data["user"] == "admin" and data["password"] == "admin":
        return {"status": "OK"}
    return {"detail": "Invalid credentials"}, 400


@http.get("/api/scan")
async def scan(_):
    return [{"ssid": "MyWiFi"}, {"ssid": "AnotherWiFi"}]


@http.get("/api/config")
async def get_config(_):
    example_config = {
        "ssid": "MyWiFi",
        "password": "password123",
        "dhcp": True,
        "local_ip": "192.168.1.100",
        "mask": "255.255.255.0",
        "dns": "8.8.8.8",
        "gateway": "192.168.1.1",
        "apn": "internet",
        "apn_user": "user123",
        "apn_password": "pass123",
        "model": "rh_temp",
        "modbus_registers": 1,
        "addr_modbus": 1,
        "bluetooth": True,
        "bluetooth_serials": "",
        "time_zone": "America/Bogota",
        "reporting_period": 60,
        "device_name": "MyDevice",
        "api_key": "abcdef123456",
        "records": [1, 2, 3, 4, 5, 6],
    }
    return example_config


@http.post("/api/config")
async def create_item(request):
    data = json.loads(request["body"])
    schema = {
        "ssid": {"type": str, "min": 4, "max": 20},
        "password": {"type": str, "min": 0, "max": 50},
        "dhcp": {"type": bool},
        "apn": {"type": str, "min": 4, "max": 50, "regex": r"^[a-zA-Z0-9._-]+$"},
        "apn_user": {"type": str, "min": 0, "max": 50},
        "apn_password": {"type": str, "min": 0, "max": 50},
        "model": {"type": str, "min": 4, "max": 30},
        "addr_modbus": {"type": int, "min": 0, "max": 120},
        "time_zone": {"type": str, "min": 4, "max": 50},
        "reporting_period": {"type": int, "min": 1, "max": 120},
        "device_name": {"type": str, "min": 4, "max": 50},
        "api_key": {"type": str, "min": 10, "max": 50},
        "bluetooth": {"type": bool},
        "records": {"type": list, "min": 1, "max": 120},
    }

    if data["bluetooth"]:
        schema["bluetooth_serials"] = {"type": str, "min": 4, "max": 120}

    if not data["dhcp"]:
        schema["local_ip"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["mask"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["gateway"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}
        schema["dns"] = {"type": str, "regex": r"^(?:\d{1,3}\.){3}\d{1,3}$"}

    valid, message = validate_dict(data, schema)
    if not valid:
        print(f"Invalid data: {message}")
        return {"detail": message}, 400

    return {"status": "OK"}


async def main():
    # Correr ambas tareas en paralelo
    await asyncio.gather(http.start())


# Iniciar el loop principal
asyncio.run(main())
