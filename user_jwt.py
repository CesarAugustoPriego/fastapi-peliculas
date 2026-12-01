"""Creación y validación de JWT para el ejemplo de la práctica."""

import jwt
import os

def createToken(data: dict) -> str:
    token: str = jwt.encode(payload=data, key=os.environ["JWT_SECRET"], algorithm="HS256")
    return token


def validateToken(token: str) -> dict:
    data: dict = jwt.decode(token, key=os.environ["JWT_SECRET"], algorithms=["HS256"])
    return data
