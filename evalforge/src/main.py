from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from evalforge.src.api.routes import app

__all__ = ["app"]
