from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import init_gateway, router as api_router, auth_router
from src.config import settings
from src.core.gateway import GuardRailGateway
from src.policies.engine import policy_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    policy_engine.load_default()
    gw = GuardRailGateway(policy=policy_engine)
    init_gateway(gw)
    print(f"[GuardRailX] v{settings.app_version} started")
    yield


app = FastAPI(
    title=settings.app_name,
    description="Production AI Security Platform for LLM Applications",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(auth_router)


@app.get("/")
async def root():
    return {"name": settings.app_name, "version": settings.app_version, "status": "running", "docs": "/docs"}


@app.get("/health")
async def health():
    return {"status": "ok", "version": settings.app_version}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8001, reload=settings.debug)
