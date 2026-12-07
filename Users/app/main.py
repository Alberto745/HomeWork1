from datetime import datetime

from fastapi import Depends, FastAPI, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Base, engine, get_session
from app.models import User

Base.metadata.create_all(engine)

app = FastAPI(title="users")


class UserIn(BaseModel):
    email: str
    name: str


class UserOut(UserIn):
    created_at: datetime


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/users", response_model=UserOut, status_code=201)
def register(data: UserIn, response: Response, session: Session = Depends(get_session)):
    user = session.get(User, data.email)
    if user is not None:
        response.status_code = 200
        return user
    user = User(**data.model_dump())
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        response.status_code = 200
        return session.get(User, data.email)
    return user


@app.get("/users/{email}", response_model=UserOut)
def get_user(email: str, session: Session = Depends(get_session)):
    user = session.get(User, email)
    if user is None:
        raise HTTPException(status_code=404, detail="utente non trovato")
    return user


@app.delete("/users/{email}", status_code=204)
def delete_user(email: str, session: Session = Depends(get_session)):
    user = session.get(User, email)
    if user is not None:
        session.delete(user)
        session.commit()