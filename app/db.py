"""Conexión única a MongoDB Atlas (PyMongo síncrono; FastAPI ejecuta los endpoints en un pool de hilos)."""
from functools import lru_cache

import certifi
from pymongo import MongoClient
from pymongo.database import Database

from app import config


@lru_cache
def get_client() -> MongoClient:
    if not config.MONGODB_URI:
        raise RuntimeError("Falta MONGODB_URI en el archivo .env")
    return MongoClient(config.MONGODB_URI, tlsCAFile=certifi.where(), appname="rag-fallas",
                       serverSelectionTimeoutMS=15000)


def get_db() -> Database:
    return get_client()[config.DB_NAME]
