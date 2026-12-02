import logging

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.exceptions import register_exception_handlers
from .routers.admin_bookings import router as admin_bookings_router
from .routers.auth import router as auth_router
from .routers.bookings import router as bookings_router
from .routers.services import router as services_router

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(title=settings.app_name)
logger.info(f"App name: {settings.app_name}")

origins = list(
    dict.fromkeys(
        [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:4173",
            settings.frontend_url,
        ]
    )
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


register_exception_handlers(app)


api_router = APIRouter()


@api_router.get("/")
async def root():
    return {"msg": "Hello from ServiceHub"}


@api_router.get("/health")
async def health():
    return {"status": "ok"}


api_router.include_router(auth_router)
api_router.include_router(services_router)
api_router.include_router(bookings_router)
api_router.include_router(admin_bookings_router)
app.include_router(router=api_router, prefix="/api/v1")
