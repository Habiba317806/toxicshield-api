"""Text classification endpoints (protected by the API key)."""
from fastapi import APIRouter, Depends
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.security import require_api_key
from app.state import classifier

MAX_BATCH = 64
router = APIRouter(dependencies=[Depends(require_api_key)])


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, examples=["You are amazing!"])


class BatchPredictRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=MAX_BATCH)


class Prediction(BaseModel):
    text: str
    label: str
    is_toxic: bool
    confidence: float
    scores: dict[str, float]


@router.post("/predict", response_model=Prediction)
async def predict(req: PredictRequest):
    results = await run_in_threadpool(classifier().predict, [req.text])
    return results[0]


@router.post("/predict/batch", response_model=list[Prediction])
async def predict_batch(req: BatchPredictRequest):
    return await run_in_threadpool(classifier().predict, req.texts)
