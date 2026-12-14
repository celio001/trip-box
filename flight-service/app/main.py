import uvicorn
from fastapi import FastAPI

from app.config import get_settings
from app.events.handlers.flight_handlers import router as flight_router
from app.infrastructure.logger import init_logger
from app.infrastructure.request_id import RequestIDMiddleware

settings = get_settings()
init_logger(settings.app_name, settings.app_version, settings.environment, log_sql=settings.debug)

app = FastAPI(title=settings.app_name, debug=settings.debug)
app.add_middleware(RequestIDMiddleware)
app.include_router(flight_router, prefix=settings.api_v1_prefix)


if __name__ == "__main__":
    uvicorn.run(app, port=8000, log_config=None)
