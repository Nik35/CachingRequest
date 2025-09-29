import redis
import json

# Configure your Redis connection here
r = redis.Redis(host='localhost', port=6379, db=0)


def cache_latest_request(app_name, request_data, max_items=20):
    """
    Cache the latest request for an app in Redis, keeping only the most recent N requests.
    """
    key = f'latest_requests:{app_name}'
    r.lpush(key, json.dumps(request_data))
    r.ltrim(key, 0, max_items - 1)

def add_new_request_to_cache(app_name, request_data, max_items=20):
    """
    Add a new request to the Redis queue for the app. Call this when a new request arrives.
    """
    cache_latest_request(app_name, request_data, max_items)

def cache_latest_requests_on_startup(app_name, requests, max_items=20):
    """
    On app startup, cache the latest N requests from the DB to Redis for fast dashboard loading.
    """
    key = f'latest_requests:{app_name}'
    # Overwrite the list with the latest N requests
    with r.pipeline() as pipe:
        pipe.delete(key)
        for req in requests[:max_items]:
            pipe.lpush(key, json.dumps(req))
        pipe.execute()

def get_latest_requests(app_name, max_items=20):
    """
    Retrieve the latest N requests for an app from Redis.
    """
    key = f'latest_requests:{app_name}'
    return [json.loads(item) for item in r.lrange(key, 0, max_items - 1)]
