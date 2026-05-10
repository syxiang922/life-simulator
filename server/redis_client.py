import json
import logging
import redis
from config import settings

logger = logging.getLogger(__name__)

_redis_pool = None


def get_redis_pool():
    global _redis_pool
    if _redis_pool is None:
        kwargs = {
            "host": settings.REDIS_HOST,
            "port": settings.REDIS_PORT,
            "db": settings.REDIS_DB,
            "decode_responses": True,
            "max_connections": 50,
        }
        if settings.REDIS_PASSWORD:
            kwargs["password"] = settings.REDIS_PASSWORD
        _redis_pool = redis.ConnectionPool(**kwargs)
    return _redis_pool


def get_redis():
    return redis.Redis(connection_pool=get_redis_pool())


def r_set(key, value, ex=None):
    r = get_redis()
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    r.set(key, value, ex=ex)


def r_get(key):
    r = get_redis()
    val = r.get(key)
    if val is None:
        return None
    try:
        return json.loads(val)
    except (json.JSONDecodeError, TypeError):
        return val


def r_delete(key):
    r = get_redis()
    r.delete(key)


def r_hset(name, key, value):
    r = get_redis()
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    r.hset(name, key, value)


def r_hget(name, key):
    r = get_redis()
    val = r.hget(name, key)
    if val is None:
        return None
    try:
        return json.loads(val)
    except (json.JSONDecodeError, TypeError):
        return val


def r_hgetall(name):
    r = get_redis()
    data = r.hgetall(name)
    result = {}
    for k, v in data.items():
        try:
            result[k] = json.loads(v)
        except (json.JSONDecodeError, TypeError):
            result[k] = v
    return result


def r_hdel(name, *keys):
    r = get_redis()
    r.hdel(name, *keys)


def r_zadd(name, mapping):
    r = get_redis()
    r.zadd(name, mapping)


def r_zrevrange(name, start, end, withscores=False):
    r = get_redis()
    return r.zrevrange(name, start, end, withscores=withscores)


def r_zremrangebyrank(name, start, end):
    r = get_redis()
    r.zremrangebyrank(name, start, end)


def r_incr(key, amount=1):
    r = get_redis()
    return r.incr(key, amount)


def r_expire(key, seconds):
    r = get_redis()
    r.expire(key, seconds)


def r_exists(key):
    r = get_redis()
    return r.exists(key)


def r_keys(pattern):
    r = get_redis()
    return r.keys(pattern)


def r_sadd(name, *values):
    r = get_redis()
    return r.sadd(name, *values)


def r_sismember(name, value):
    r = get_redis()
    return r.sismember(name, value)


def r_srem(name, *values):
    r = get_redis()
    return r.srem(name, *values)


def r_smembers(name):
    r = get_redis()
    return r.smembers(name)


def r_hincrby(name, key, amount=1):
    r = get_redis()
    return r.hincrby(name, key, amount)


def r_lpush(name, *values):
    r = get_redis()
    serialized = []
    for v in values:
        if isinstance(v, (dict, list)):
            serialized.append(json.dumps(v, ensure_ascii=False))
        else:
            serialized.append(str(v))
    return r.lpush(name, *serialized)


def r_lrange(name, start, end):
    r = get_redis()
    return r.lrange(name, start, end)
