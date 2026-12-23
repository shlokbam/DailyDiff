from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional

class SubscribeRequest(BaseModel):
    email: EmailStr = Field(..., description="The email address of the subscriber")

class UnsubscribeRequest(BaseModel):
    email: EmailStr = Field(..., description="The email address to unsubscribe")

class BriefItem(BaseModel):
    category: str = Field(..., description="E.g., Tech Shift, Cool Tool, Career & Learning, Ecosystem Update, Watchlist")
    title: str = Field(..., description="Headline of the update")
    description: str = Field(..., description="Description of what happened")
    why_it_matters: str = Field(..., description="Rationale for importance")
    who_cares: str = Field(..., description="Target audience group descriptions")
    verdict: str = Field(..., description="Actionable recommendation verdict (WATCH, INTEGRATE, READ, IGNORE)")
    confidence: Optional[int] = Field(None, ge=0, le=100, description="Optional legacy confidence score out of 100")
    source_url: Optional[str] = Field(None, description="Primary link or reference URL")

class DailyBriefGroup(BaseModel):
    date: str = Field(..., description="ISO Date string YYYY-MM-DD")
    published_at: str = Field(..., description="ISO Timestamp of publication")
    briefs: List[BriefItem] = Field(..., description="List of the 5 curated briefs for this day")

class NearMiss(BaseModel):
    title: str
    url: str

class EditionEmail(DailyBriefGroup):
    """An edition as emailed: the briefs plus what was cut. The extras are optional, so older runs still send."""
    found: Optional[int] = Field(None, ge=0, description="How many headlines the Scout found")
    near_misses: List[NearMiss] = Field(default_factory=list, description="Passed the fact check but not the final pick")
