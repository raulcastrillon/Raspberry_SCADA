import asyncio

try:
    import ssl
except ImportError:
    ssl = None


class ClientResponse:
    def __init__(self, reader):
        self.content = reader

    async def read(self, sz=-1):
        return await self.content.read(sz)

    def __repr__(self):
        return "<ClientResponse %d %s>" % (self.status, self.headers)


class ChunkedClientResponse(ClientResponse):
    def __init__(self, reader):
        self.content = reader
        self.chunk_size = 0

    async def read(self, sz=4 * 1024 * 1024):
        if self.chunk_size == 0:
            line = await self.content.readline()
            # print("chunk line:", l)
            line = line.split(b";", 1)[0]
            self.chunk_size = int(line, 16)
            # print("chunk size:", self.chunk_size)
            if self.chunk_size == 0:
                # End of message
                sep = await self.content.read(2)
                assert sep == b"\r\n"
                return b""
        data = await self.content.read(min(sz, self.chunk_size))
        self.chunk_size -= len(data)
        if self.chunk_size == 0:
            sep = await self.content.read(2)
            assert sep == b"\r\n"
        return data

    def __repr__(self):
        return "<ChunkedClientResponse %d %s>" % (self.status, self.headers)


async def request_raw(method, url, data=None, headers=None):
    try:
        proto, dummy, host, path = url.split("/", 3)
    except ValueError:
        proto, dummy, host = url.split("/", 2)
        path = ""

    is_https = proto == "https:"
    if ":" in host:
        host, port = host.split(":")
        port = int(port)
    else:
        port = 443 if is_https else 80

    if proto not in ("http:", "https:"):
        raise ValueError("Unsupported protocol: " + proto)

    if is_https:
        if ssl is None:
            raise RuntimeError("ssl module required for HTTPS")
        reader, writer = await asyncio.open_connection(host, port, ssl=True)
    else:
        reader, writer = await asyncio.open_connection(host, port)
    # Use protocol 1.0, because 1.1 always allows to use chunked
    # transfer-encoding But explicitly set Connection: close, even
    # though this should be default for 1.0, because some servers
    # misbehave w/o it.
    query = "%s /%s HTTP/1.0\r\nHost: %s\r\nConnection: close\r\nUser-Agent: compat\r\n" % (
        method,
        path,
        host,
    )
    if headers:
        for k, v in headers.items():
            query += f"{k}: {v}\r\n"
    if data is not None:
        if isinstance(data, str):
            data = data.encode("latin-1")
        query += "Content-Length: %d\r\n" % len(data)
    query += "\r\n"
    await writer.awrite(query.encode("latin-1"))
    if data is not None:
        await writer.awrite(data)
    return reader


async def request(method, url, data=None, headers=None):
    redir_cnt = 0
    while redir_cnt < 2:
        reader = await request_raw(method, url, data, headers)
        headers_list = []
        sline = await reader.readline()
        sline = sline.split(None, 2)
        status = int(sline[1])
        chunked = False
        while True:
            line = await reader.readline()
            if not line or line == b"\r\n":
                break
            headers_list.append(line)
            if line.startswith(b"Transfer-Encoding:"):
                if b"chunked" in line:
                    chunked = True
            elif line.startswith(b"Location:"):
                url = line.rstrip().split(None, 1)[1].decode("latin-1")

        if 301 <= status <= 303:
            redir_cnt += 1
            await reader.aclose()
            continue
        break

    if chunked:
        resp = ChunkedClientResponse(reader)
    else:
        resp = ClientResponse(reader)
    resp.status = status
    resp.headers = headers_list
    return resp


#############

import network
import time
import binascii
import json

# Reemplaza con tu SSID y contraseña
SSID = "On.Going"
PASSWORD = "Felicidad*2025"


def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)  # Interfaz Station (cliente Wi-Fi)
    wlan.active(True)  # Activar Wi-Fi
    if not wlan.isconnected():
        print("Conectando a la red WiFi...")
        wlan.connect(SSID, PASSWORD)
        timeout = 10  # segundos
        start = time.time()
        while not wlan.isconnected():
            if time.time() - start > timeout:
                print("⛔ Tiempo de espera agotado")
                return False
            time.sleep(1)
    print("✅ Conectado:", wlan.ifconfig())
    return True


# Llamada a la función
conectar_wifi()


async def request(method, url, data=None, headers=None):
    redir_cnt = 0
    while redir_cnt < 2:
        reader = await request_raw(method, url, data, headers)
        headers_list = []
        sline = await reader.readline()
        sline = sline.split(None, 2)
        status = int(sline[1])
        chunked = False
        while True:
            line = await reader.readline()
            if not line or line == b"\r\n":
                break
            headers_list.append(line)
            if line.startswith(b"Transfer-Encoding:"):
                if b"chunked" in line:
                    chunked = True
            elif line.startswith(b"Location:"):
                url = line.rstrip().split(None, 1)[1].decode("latin-1")

        if 301 <= status <= 303:
            redir_cnt += 1
            await reader.aclose()
            continue
        break

    if chunked:
        resp = ChunkedClientResponse(reader)
    else:
        resp = ClientResponse(reader)
    resp.status = status
    resp.headers = headers_list
    return resp


def auth_basic():
    credentials = "{}:{}".format("admin", "AdAl7eU7Z4hA")
    return binascii.b2a_base64(credentials.encode()).strip().decode()


async def main():
    headers = {
        "Authorization": f"Basic {auth_basic()}",
    }

    response = await request("GET", "http://box.fracttal.com/iot/sense/queue", headers=headers)
    data = await response.read()
    data = json.loads(data)
    print(data)
    # Aquí puedes procesar la respuesta como dese

    data = json.dumps(data)
    response = await request("POST", "/iot/sense/io_log", headers=headers, data=data)
    data = await response.read()
    data = json.loads(data)
    print(data)


asyncio.run(main())
