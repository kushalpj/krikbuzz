"""Tells connected WebSockets that something changed."""
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db.models import F

from .models import Match

log = logging.getLogger(__name__)


def group_name(match_id):
    return f"match_{match_id}"


def bump_version(match_id):
    """Mark the match as changed. Call inside the same transaction as the change."""
    Match.objects.filter(pk=match_id).update(version=F("version") + 1)


def wake_clients(match_id):
    """Send a signal through Redis. If it fails, clients still check the database."""
    try:
        async_to_sync(get_channel_layer().group_send)(group_name(match_id), {"type": "wake"})
    except Exception:  # the live score must not depend on Redis being up
        log.warning("Could not signal clients", exc_info=True)
