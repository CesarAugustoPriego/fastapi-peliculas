"""API de películas con FastAPI y SQLite siguiendo el ejemplo de clase.

Ejecutar: python -m uvicorn main:app --reload --port 4000
Documentación: http://127.0.0.1:4000/docs
"""
import os
from pathlib import Path as FilePath
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.security import HTTPBearer
from jwt import InvalidTokenError
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from bd.database import Session, engine, Base
from models.movie import Movie as ModelMovie
from user_jwt import createToken, validateToken
from fastapi.middleware.cors import CORSMiddleware

load_dotenv(FilePath(__file__).with_name(".env"))


app = FastAPI(title="Aprendiendo FastAPI",
              description="Una API en los primeros pasos", version="0.0.1")
Base.metadata.create_all(bind=engine)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5500",
        "https://fastapi-peliculas-sigma.vercel.app",
    ],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

class User(BaseModel):
    email: str
    password: str


class Movie(BaseModel):
    id: Optional[int] = Field(default=None, ge=1, le=100)
    title: str = Field(default="Titulo de la pelicula", min_length=3, max_length=60)
    overview: str = Field(default="Descripcion de la pelicula", min_length=3, max_length=60)
    year: int = Field(default=2023)
    rating: float = Field(ge=1, le=10)
    category: str = Field(default="Aqui va la categoria", min_length=3, max_length=40)


class BearerJWT(HTTPBearer):
    async def __call__(self, request: Request):
        auth = await super().__call__(request)
        try:
            data = validateToken(auth.credentials)
        except InvalidTokenError:
            raise HTTPException(status_code=401, detail="Token inválido",
                                headers={"WWW-Authenticate": "Bearer"}) from None
        if data.get("email") != os.environ["APP_EMAIL"]:
            raise HTTPException(status_code=403, detail="Credenciales inválidas")
        return auth


@app.get("/", tags=["inicio"], response_class=HTMLResponse,
         status_code=200, dependencies=[Depends(BearerJWT())])
def read_root():
    return HTMLResponse(content="<h2>Hola mundo!</h2>")


@app.get("/movies", tags=["Movies"], status_code=200,
         dependencies=[Depends(BearerJWT())])
def get_movies():
    db = Session()
    try:
        data = db.query(ModelMovie).order_by(ModelMovie.id).all()
        return JSONResponse(content=jsonable_encoder(data))
    finally:
        db.close()


@app.get("/movies/{id}", tags=["Movies"], status_code=200,
         dependencies=[Depends(BearerJWT())])
def get_movie(id: int = Path(ge=1, le=100)):
    db = Session()
    try:
        data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if data is None:
            raise HTTPException(status_code=404, detail="Pelicula no encontrada")
        return JSONResponse(content=jsonable_encoder(data))
    finally:
        db.close()


@app.get("/movies/", tags=["Movies"], status_code=200,
         dependencies=[Depends(BearerJWT())])
def get_movies_by_category(category: str = Query(min_length=3, max_length=15)):
    db = Session()
    try:
        data = db.query(ModelMovie).filter(ModelMovie.category == category).all()
        return JSONResponse(content=jsonable_encoder(data))
    finally:
        db.close()


@app.post("/movies/", tags=["Movies"], status_code=201,
          dependencies=[Depends(BearerJWT())])
def create_movie(movie: Movie):
    db = Session()
    try:
        data = movie.model_dump()
        if data["id"] is None:
            used_ids = {row.id for row in db.query(ModelMovie).all()}
            data["id"] = next((i for i in range(1, 101) if i not in used_ids), None)
            if data["id"] is None:
                raise HTTPException(status_code=409, detail="No hay identificadores disponibles")
        if db.query(ModelMovie).filter(ModelMovie.id == data["id"]).first():
            raise HTTPException(status_code=409, detail="Ya existe una pelicula con ese id")
        newMovie = ModelMovie(**data)
        db.add(newMovie)
        db.commit()
        db.refresh(newMovie)
        return JSONResponse(status_code=201,
                            content={"message": "Se ha cargado una nueva pelicula",
                                     "movie": jsonable_encoder(newMovie)})
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ya existe una pelicula con ese id") from None
    finally:
        db.close()


@app.put("/movies/{id}", tags=["Movies"], status_code=200,
         dependencies=[Depends(BearerJWT())])
def update_movie(movie: Movie, id: int = Path(ge=1, le=100)):
    db = Session()
    try:
        data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if data is None:
            raise HTTPException(status_code=404, detail="Pelicula no encontrada")
        data.title = movie.title
        data.overview = movie.overview
        data.year = movie.year
        data.rating = movie.rating
        data.category = movie.category
        db.commit()
        db.refresh(data)
        return JSONResponse(content={"message": "Se ha modificado la pelicula",
                                     "movie": jsonable_encoder(data)})
    finally:
        db.close()


@app.delete("/movies/{id}", tags=["Movies"], status_code=200,
            dependencies=[Depends(BearerJWT())])
def delete_movie(id: int = Path(ge=1, le=100)):
    db = Session()
    try:
        data = db.query(ModelMovie).filter(ModelMovie.id == id).first()
        if data is None:
            raise HTTPException(status_code=404, detail="Pelicula no encontrada")
        db.delete(data)
        db.commit()
        return JSONResponse(content={"message": "Se ha eliminado una pelicula"})
    finally:
        db.close()


@app.post("/login", tags=["authentication"])
def login(user: User):
    if user.email == os.environ["APP_EMAIL"] and user.password == os.environ["APP_PASSWORD"]:
        return JSONResponse(content=createToken({"email": user.email}))
    raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
