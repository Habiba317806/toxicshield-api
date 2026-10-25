"""Scan screen: check any text with the model (logged-in app users), and the category list."""
from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.deps import current_user
from app.models import User
from app.state import classifier

router = APIRouter(tags=["scan"])

# Shown in the app: title, colour and the "Why is this toxic?" explanation for each category.
LABEL_INFO = [
    {"id": "Death Threat", "title": "Death Threat", "color": "#D64545",
     "why": "This comment contains a direct threat of harm or death towards a person."},
    {"id": "Vulgar Language", "title": "Vulgar Language", "color": "#E08A1E",
     "why": "This comment uses insults or profanity aimed at someone."},
    {"id": "Religious Attack", "title": "Religious Attack", "color": "#8E5BD9",
     "why": "This comment attacks or insults people because of their religion."},
    {"id": "Ethnicity Discrimination", "title": "Ethnicity", "color": "#2F80ED",
     "why": "This comment attacks or stereotypes people because of their race or ethnicity."},
    {"id": "body_shaming", "title": "Body Shaming", "color": "#D6458E",
     "why": "This comment mocks someone's body, weight or appearance."},
    {"id": "Non-Toxic", "title": "Non-Toxic", "color": "#2BA36B",
     "why": "This comment looks like a normal, respectful comment."},
]


class ScanRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


@router.post("/scan")
async def scan(req: ScanRequest, user: User = Depends(current_user)):
    """Same result format as /predict, but for logged-in app users (no API key on the phone)."""
    return (await run_in_threadpool(classifier().predict, [req.text]))[0]


@router.get("/labels")
def labels():
    return LABEL_INFO
