"""Explicit opt-in. Never imported by config.settings."""
from .settings import *  # noqa: F403
import os

DEBUG = False
domain = os.environ['AOKB_DOMAIN']
ALLOWED_HOSTS = [domain, 'backend', '127.0.0.1']
CSRF_TRUSTED_ORIGINS = ['https://' + domain]
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE = True
SESSION_COOKIE_NAME = 'aokb_prod_session'
# Keep csrftoken: frontend/app/api/index.js reads this cookie.
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
INSTALLED_APPS = [*INSTALLED_APPS, 'production.apps.Protection']
MIDDLEWARE = ['production.edge.ClientAddress', *MIDDLEWARE, 'production.public_cache.PublicCache']
AUTHENTICATION_BACKENDS = ['production.login.LimitedBackend']
REST_FRAMEWORK = {**REST_FRAMEWORK, 'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer']}
GATEWAY_IP = os.environ['GATEWAY_IP']
LOGIN_LIMIT = int(os.getenv('LOGIN_LIMIT', '5'))
if not 1 <= LOGIN_LIMIT <= 100:
    raise ValueError('LOGIN_LIMIT must be 1..100')
PUBLIC_CACHE = os.getenv('PUBLIC_CACHE', '1') == '1'
