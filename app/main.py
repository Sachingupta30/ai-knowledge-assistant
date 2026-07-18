from fastapi import FastAPI
from app.config import settings
from app.api import auth_routes, document_routes, chat_routes

# Set up logging first
from app.core.logging_config import setup_logging
setup_logging()

app = FastAPI(title=settings.APP_NAME)

app.include_router(auth_routes.router, prefix="/auth", tags=["Authentication"])
app.include_router(document_routes.router, prefix="/documents", tags=["Documents"])
app.include_router(chat_routes.router, prefix="/chat", tags=["Chat"])


@app.get("/health")
def health_check():
    return {"status": "ok", "app_name": settings.APP_NAME}