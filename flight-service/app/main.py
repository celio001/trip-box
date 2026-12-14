import uvicorn
from fastapi import FastAPI

from app.config import get_settings
from app.events.handlers.flight_handlers import router as flight_router

settings = get_settings()

app = FastAPI(title=settings.app_name, debug=settings.debug)
app.include_router(flight_router, prefix=settings.api_v1_prefix)


if __name__ == "__main__":
    uvicorn.run(app, port=8000)
