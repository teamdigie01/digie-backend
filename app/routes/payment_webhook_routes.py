from fastapi import APIRouter, Depends, status, HTTPException, Request, Response
from sqlalchemy.orm import Session
import hmac
import hashlib
import logging

from app.db.session import get_db
from app.services.transaction_service import TransactionService
from app.config.config import settings 

router = APIRouter(prefix="/payments", tags=["Payment Webhooks"])

@router.post(
    "/webhook/paychangu",
    status_code=status.HTTP_200_OK,
    summary="Webhook for PayChangu payment confirmation"
)
async def handle_paychangu_webhook(
    request: Request,
    db: Session = Depends(get_db)
):
    """
    Handles server-to-server payment confirmation from PayChangu.
    This endpoint verifies the webhook, fulfills the order,
    and notifies the client via WebSocket.
    """
    
    # 1. Get the signature from the header
    signature = request.headers.get("x-paychangu-signature")
    if not signature:
        logging.error("Webhook from PayChangu missing 'x-paychangu-signature' header")
        raise HTTPException(status_code=400, detail="Missing signature")
        
    # 2. Get the raw body
    body = await request.body()
    
    # 3. Verify the signature
    try:
        secret = settings.PAYCHANGU_WEBHOOK_SECRET
        hash_val = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(hash_val, signature):
            logging.error("Invalid PayChangu webhook signature")
            raise HTTPException(status_code=401, detail="Invalid signature")
    except AttributeError:
        logging.error("PAYCHANGU_WEBHOOK_SECRET is not set in .env")
        raise HTTPException(status_code=500, detail="Webhook processor not configured")
        
    # 4. If signature is valid, process the data
    try:
        data = await request.json()
        service = TransactionService(db)
        
        # This is the async function that does all the work
        await service.handle_webhook_payment(data) 
        
        # 5. Return 200 OK to PayChangu *immediately*
        return {"status": "received"}
        
    except Exception as e:
        logging.error(f"Webhook processing error: {e}")
        raise HTTPException(status_code=400, detail=f"Error processing webhook: {e}")