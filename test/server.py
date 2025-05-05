from fastapi import FastAPI
from pydantic import BaseModel

# uvicorn server:app --host 0.0.0.0 --reload

app = FastAPI(debug=True)


# Define a model for POST request body
class Item(BaseModel):
    name: str
    email: str = None


# Define a model for POST request body
class User(BaseModel):
    user: str
    password: str = None


@app.post("/api/user")
def user_password(item: User):
    if item.user == "admin" and item.password == "admin":
        return {"status": "OK"}
    return {"error": "Invalid credentials"}


@app.post("/api/config")
def create_item(item: Item):
    return {"name": item.name, "email": item.email}
