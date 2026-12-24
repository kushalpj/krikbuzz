"""The entry point. HTTP requests go to Django, WebSockets go to Channels."""
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.asgi import get_asgi_application

django_app = get_asgi_application()  # must run before importing our own code

from channels.routing import ProtocolTypeRouter, URLRouter
from django.urls import path

from matches.consumers import MatchConsumer

application = ProtocolTypeRouter(
    {
        "http": django_app,
        # Public and read-only: clients receive scores but cannot send anything.
        "websocket": URLRouter([path("ws", MatchConsumer.as_asgi())]),
    }
)
