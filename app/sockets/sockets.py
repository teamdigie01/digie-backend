import socketio
from .handlers import register_socket_events

sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins="*")
register_socket_events(sio)

def socket_app(fastapi_app):
    return socketio.ASGIApp(sio, other_asgi_app=fastapi_app)
