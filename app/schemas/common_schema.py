from pydantic import BaseModel

class ActionResponse(BaseModel):
    """Uniform response for create/update/delete actions."""
    detail: str
    status: str = "success"