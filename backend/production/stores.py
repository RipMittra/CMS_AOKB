from redis import Redis
from redis.backoff import NoBackoff
from redis.retry import Retry


def client(host):
    return Redis(host=host, socket_connect_timeout=0.25, socket_timeout=0.5,
                 retry=Retry(NoBackoff(), 0), max_connections=48)


# Separate memory budgets: evicting public JSON must never clear login penalties.
pages = client('page-cache')
limits = client('login-store')
