import logging
import secrets

from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.utils.crypto import salted_hmac
from redis.exceptions import RedisError
from rest_framework.exceptions import APIException, Throttled

from .stores import limits

log = logging.getLogger('django.security.aokb')

# Reserve a unique slot BEFORE password verification. Remove only this slot
# on success, never erase other users' failures on a shared hospital IP.
RESERVE = """
local now = tonumber(redis.call('TIME')[1])
local locked = redis.call('TTL', KEYS[2])
if locked >= 0 then return math.max(1, locked) end
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', now-600)
redis.call('ZREMRANGEBYSCORE', KEYS[4], '-inf', now-60)
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 2 end
if redis.call('ZCARD', KEYS[4]) >= 20 then return 60 end
redis.call('ZADD', KEYS[1], now, ARGV[1])
redis.call('EXPIRE', KEYS[1], 600)
redis.call('ZADD', KEYS[4], now, ARGV[1])
redis.call('EXPIRE', KEYS[4], 60)
return 0
"""
FINISH = """
if ARGV[3] == 'ok' then
    redis.call('ZREM', KEYS[1], ARGV[1])
    redis.call('ZREM', KEYS[4], ARGV[1])
    return 0
end
if not redis.call('ZSCORE', KEYS[1], ARGV[1]) then return 0 end
local now = tonumber(redis.call('TIME')[1])
redis.call('ZREMRANGEBYSCORE', KEYS[5], '-inf', now-600)
redis.call('ZADD', KEYS[5], now, ARGV[1])
redis.call('EXPIRE', KEYS[5], 600)
if redis.call('ZCARD', KEYS[5]) < tonumber(ARGV[2]) then return 0 end
local strikes = redis.call('INCR', KEYS[3])
redis.call('EXPIRE', KEYS[3], 86400)
local wait = 900
if strikes == 2 then wait = 3600 elseif strikes > 2 then wait = 14400 end
redis.call('SET', KEYS[2], 1, 'EX', wait)
redis.call('DEL', KEYS[1], KEYS[5])
return wait
"""


class Unavailable(APIException):
    status_code = 503
    default_detail = 'Вход временно недоступен. Повторите попытку позже.'


def reject(seconds):
    exc = Throttled(wait=seconds)
    exc.detail = f'Слишком много попыток входа. Повторите через {seconds // 60} мин. {seconds % 60} сек.'
    raise exc


class LimitedBackend(ModelBackend):
    def authenticate(self, request, username=None, password=None, **kwargs):
        if request is None or not isinstance(username, str) or not isinstance(password, str):
            return None
        ip = request.META['REMOTE_ADDR']
        account = salted_hmac('login-limit', username.strip().casefold(), algorithm='sha256').hexdigest()
        keys = ['slots:'+ip, 'lock:'+ip, 'strike:'+ip, 'account:'+account, 'failed:'+ip]
        args = [secrets.token_hex(16), settings.LOGIN_LIMIT]
        try:
            wait = limits.eval(RESERVE, len(keys), *keys, *args)
            if wait:
                reject(wait)
            user = super().authenticate(request, username, password, **kwargs)
            wait = limits.eval(FINISH, len(keys), *keys, *args, 'ok' if user else 'fail')
            if wait:
                log.warning('Login temporarily blocked ip=%s seconds=%s', ip, wait)
                reject(wait)
            return user
        except RedisError as error:
            log.error('Login protection unavailable', exc_info=True)
            raise Unavailable() from error
