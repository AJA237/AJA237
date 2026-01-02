from fastapi import FastAPI
from contextlib import asynccontextmanager
from cron_manager import cron_manager
from app.api.cron_routes import router as cron_router
import logging
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("DISABLE_INTERNAL_SCHEDULER", "False").lower() == "true":
        logger.info("DISABLE_INTERNAL_SCHEDULER is true. Skipping internal scheduler startup.")
    else:
        logger.info("Application starting with internal scheduler...")
        await cron_manager.start()

    yield

    logger.info("Application shutting down...")
    if cron_manager.is_running():
        cron_manager.shutdown()

app = FastAPI(lifespan=lifespan)
app.include_router(cron_router)

@app.get("/")
async def root():
    return {"message": "Hello World"}
