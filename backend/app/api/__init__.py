from fastapi import APIRouter
from .orders import router as orders_router
from .sync   import router as sync_router

api_router = APIRouter(prefix="/api")
api_router.include_router(orders_router)
api_router.include_router(sync_router)
