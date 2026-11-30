from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field

Category = Literal['blocked_drain','flooding','pothole','illegal_dumping','streetlight_out','bad_odour']
class Complaint(BaseModel):
    complaint_id: str
    description: str = Field(min_length=1)
    category: Category
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    created_at: datetime
    status: Literal['submitted','resolved'] = 'submitted'
    resolved_at: datetime | None = None
    data_origin: Literal['synthetic','nyc311','resident_submission']
