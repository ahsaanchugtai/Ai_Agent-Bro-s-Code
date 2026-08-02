from pydantic import BaseModel
from typing import Optional


class Lead(BaseModel):
    business_name: str
    category: str
    city: str
    address: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    email: Optional[str] = None
    country_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: str = "new"  # new -> contacted -> interested -> meeting -> closed


class FindLeadsRequest(BaseModel):
    niche: str
    location: str
    limit: int = 20
    