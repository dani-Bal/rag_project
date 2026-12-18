from fastapi import FastAPI

from rag_project.api.dependencies import conversation_store_lifespan
from rag_project.api.health import router as health_router
from rag_project.api.questions import router as question_router
from rag_project.api.upload import router as upload_router


def build_app() -> FastAPI:
    app = FastAPI(title="RAG Project", lifespan=conversation_store_lifespan)
    app.include_router(router=question_router)
    app.include_router(router=upload_router)
    app.include_router(router=health_router)
    return app
