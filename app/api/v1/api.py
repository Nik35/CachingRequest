
from fastapi import APIRouter, Query
from app.utils.redis_cache import get_latest_requests

router = APIRouter()

@router.get("/latest-requests/{app_name}")
def latest_requests(app_name: str, max_items: int = Query(20, le=100)):
	"""
	Get the latest N requests for a given app from Redis.
	"""
	return {"app": app_name, "latest_requests": get_latest_requests(app_name, max_items)}
