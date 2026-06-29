"""
Notification service.

If Twilio credentials are present in the environment, real SMS is sent.
Otherwise messages are logged to the console so the whole flow runs locally
with zero external setup.

Required env vars for live SMS:
    TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER
"""
import os
import logging

logger = logging.getLogger("safecircle.notify")

_SID = os.getenv("TWILIO_ACCOUNT_SID")
_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
_FROM = os.getenv("TWILIO_FROM_NUMBER")

_client = None
if _SID and _TOKEN and _FROM:
    try:
        from twilio.rest import Client
        _client = Client(_SID, _TOKEN)
        logger.info("Twilio configured — live SMS enabled.")
    except ImportError:
        logger.warning("twilio package not installed; falling back to console.")


def send_sms(to: str, body: str) -> None:
    """Send an SMS, or log it if Twilio isn't configured."""
    if _client and _FROM:
        _client.messages.create(to=to, from_=_FROM, body=body)
        logger.info("SMS sent to %s", to)
    else:
        # Local/dev fallback — prints so you can see exactly what would be sent.
        print(f"\n[SMS -> {to}]\n{body}\n")


def notify_session_started(contact_name: str, contact_phone: str,
                           user_name: str, track_url: str) -> None:
    body = (
        f"{user_name} je aktivirala SafeDate i deli lokaciju sa tobom. "
        f"Prati uzivo: {track_url}"
    )
    send_sms(contact_phone, body)


def notify_sos(contact_name: str, contact_phone: str, user_name: str,
               track_url: str, lat=None, lng=None) -> None:
    loc = f" Lokacija: https://maps.google.com/?q={lat},{lng}" if lat and lng else ""
    body = (
        f"HITNO: {user_name} je aktivirala SOS u SafeCircle aplikaciji.{loc} "
        f"Prati uzivo: {track_url}"
    )
    send_sms(contact_phone, body)
