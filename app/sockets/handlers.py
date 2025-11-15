import socketio
import logging 

def register_socket_events(sio: socketio.AsyncServer):
    @sio.event
    async def connect(sid, environ):
        logging.info(f"🔌 Client connected: {sid}")

    @sio.event
    async def disconnect(sid):
        logging.info(f"❌ Client disconnected: {sid}")

    @sio.event
    async def message(sid, data):
        logging.info(f"📨 Message from {sid}: {data}")
        await sio.emit("response", {"message": "Message received!"})

    # --- HANDLER FOR PAYMENTS ---
    @sio.on("subscribe_to_transaction")
    async def handle_subscribe(sid, data):
        """
        A client (frontend) calls this after initiating a payment
        to listen for updates for that specific transaction.
        """
        transaction_id = data.get("transaction_id")
        if not transaction_id:
            logging.warning(f"Client {sid} tried to subscribe with no transaction_id")
            await sio.emit("error", {"message": "transaction_id is required"}, room=sid)
            return

        # Create a unique room name for this specific transaction
        room_name = f"transaction_{transaction_id}"
        logging.info(f"Client {sid} is joining room {room_name}")
        
        # Add the client to the room
        await sio.enter_room(sid, room_name)
        
        # Send a confirmation back to just that client
        await sio.emit(
            "subscribed", 
            {"message": f"Successfully subscribed to updates for {transaction_id}"}, 
            room=sid
        )