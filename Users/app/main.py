from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import text

from app.db import create_table, engine

create_table()

app = FastAPI(title="users")


class NewUser(BaseModel):
    email: str
    name: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/users")
def register(user: NewUser, response: Response):
    with engine.begin() as conn:
        inserted = conn.execute(
            text("""
                INSERT INTO users (email, name)
                VALUES (:email, :name)
                ON CONFLICT (email) DO NOTHING
                RETURNING email
            """),
            {"email": user.email, "name": user.name},
        ).first()

        row = conn.execute(
            text("SELECT email, name, created_at FROM users WHERE email = :email"),
            {"email": user.email},
        ).mappings().first()

    if inserted:
        response.status_code = 201
    else:
        response.status_code = 200
    return dict(row)


@app.get("/users/{email}")
def get_user(email: str):
    with engine.begin() as conn:
        row = conn.execute(
            text("SELECT email, name, created_at FROM users WHERE email = :email"),
            {"email": email},
        ).mappings().first()

    if row is None:
        raise HTTPException(status_code=404, detail="utente non trovato")
    return dict(row)


@app.delete("/users/{email}", status_code=204)
def delete_user(email: str):
    with engine.begin() as conn:
        conn.execute(
            text("DELETE FROM users WHERE email = :email"),
            {"email": email},
        )