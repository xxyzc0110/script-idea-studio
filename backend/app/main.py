from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, SessionLocal, engine, migrate_schema
from .routers import exports, generation, materials, projects, prompt
from .seed import seed_demo_if_empty

Base.metadata.create_all(bind=engine)
migrate_schema()

app = FastAPI(title=settings.app_name, version=settings.version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router)
app.include_router(materials.router)
app.include_router(generation.router)
app.include_router(exports.router)
app.include_router(prompt.router)


@app.on_event("startup")
def on_startup():
    if settings.seed_demo:
        db = SessionLocal()
        try:
            seed_demo_if_empty(db)
        finally:
            db.close()


@app.get("/")
def root():
    return {"name": settings.app_name, "version": settings.version, "docs": "/docs"}
