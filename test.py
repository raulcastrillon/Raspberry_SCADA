import requests

sha_display = "0.0.0"
model = "rh_temp"

# URL del servidor de actualización
url = "https://fota.fracttal.io/fota/MPY/ota.json"
url_display = None
length = None


# Realizar la solicitud GET al servidor
response = requests.get(url)
# Verificar el código de estado de la respuesta
if response.status_code == 200:
    # Obtener el contenido de la respuesta
    data = response.json()
    # Imprimir el contenido
    print("Contenido del servidor de actualización:")
    for value in data["tft_files"]:
        if model in value["name"] and value["sha"] != sha_display:
            url_display = f"https://fota.fracttal.io/fota/MPY/{model}_display.tft"
            length = value["length"]
            break

    response = requests.get(url_display)

    with open("display.tft", "wb") as f:
        f.write(response.content)

    response.close()

    display.update(  "display.tft", length)

else:
    print(f"Error al acceder al servidor: {response.status_code}")
