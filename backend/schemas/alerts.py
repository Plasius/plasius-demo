from datetime import datetime
from pydantic import BaseModel


class AlertSchema(BaseModel):
    id: int
    ticker: str | None
    alert_type: str
    message: str
    created_at: datetime
    expires_at: datetime
    dismissed: bool

    model_config = {"from_attributes": True}
