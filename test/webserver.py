from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

app = FastAPI()


app.mount(
    "/data",
    StaticFiles(directory="/Users/alejo/github/fracttal-mpy/data"),
    name="static",
)


@app.get("/")
def root():
    return {"message": "Ve a /static/index.html para ver el archivo HTML"}
