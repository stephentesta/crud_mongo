from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import close_db, init_db
from app.routes import files as files_router
from app.routes import item as item_router
from app.routes import workflows as workflows_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(title="Mongo CRUD", version="0.1.0", lifespan=lifespan)

app.include_router(item_router.router, prefix="/api/v1")
app.include_router(files_router.router, prefix="/api/v1")
app.include_router(workflows_router.router, prefix="/api/v1")


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}
