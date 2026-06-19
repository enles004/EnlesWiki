import asyncio
import weakref
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from config import get_config_main
 
_loop_clients = weakref.WeakKeyDictionary()
 
def get_mongo_client() -> AsyncIOMotorClient:
    try:
        loop = asyncio.get_running_loop()
        if loop not in _loop_clients:
            config = get_config_main()
            _loop_clients[loop] = AsyncIOMotorClient(config.mongo.uri)
        return _loop_clients[loop]
    except RuntimeError:
        # Fallback for sync contexts or before loop starts
        config = get_config_main()
        return AsyncIOMotorClient(config.mongo.uri)


def get_mongo_db() -> AsyncIOMotorDatabase:
    client = get_mongo_client()
    config = get_config_main()
    return client[config.mongo.database]
