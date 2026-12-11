import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat

logger = logging.getLogger(__name__)
DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / "champion.joblib"


class ChurnInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenure_months: Annotated[int, Field(strict=True, ge=0)]
    monthly_fee: Annotated[FiniteFloat, Field(strict=True, ge=0)]
    support_calls: Annotated[int, Field(strict=True, ge=0)]
    contract: Literal["month-to-month", "one-year", "two-year"]
    internet_service: Literal["fiber", "dsl", "none"]


class ChurnPrediction(BaseModel):
    churn_prediction: Literal[0, 1]
    churn_probability: Annotated[FiniteFloat, Field(ge=0, le=1)]


def create_app(model_path: Path | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.model = None
        path = model_path or Path(os.getenv("MODEL_PATH") or DEFAULT_MODEL_PATH)
        try:
            model = joblib.load(path)
            features = tuple(model.feature_names_in_)
            if set(features) != set(ChurnInput.model_fields):
                raise ValueError("Champion features do not match ChurnInput")
            classes = model.classes_.tolist()
            if set(classes) != {0, 1} or not all(
                callable(getattr(model, method, None))
                for method in ("predict", "predict_proba")
            ):
                raise ValueError("Expected a binary churn classifier")
            app.state.features = features
            app.state.churn_index = classes.index(1)
            app.state.model = model
        except Exception:
            logger.exception("Could not load champion model from %s", path)
        yield

    app = FastAPI(title="Customer Churn API", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        details = [
            {key: error[key] for key in ("loc", "msg", "type")}
            for error in exc.errors()
        ]
        return JSONResponse(status_code=422, content={"detail": details})

    @app.get("/health")
    def health(request: Request) -> dict[str, str]:
        if request.app.state.model is None:
            raise HTTPException(status_code=503, detail="Model unavailable")
        return {"status": "ok"}

    @app.post("/predict", response_model=ChurnPrediction)
    def predict(payload: ChurnInput, request: Request) -> ChurnPrediction:
        state = request.app.state
        if state.model is None:
            raise HTTPException(status_code=503, detail="Model unavailable")
        row = pd.DataFrame([payload.model_dump()], columns=state.features)
        try:
            return ChurnPrediction(
                churn_prediction=int(state.model.predict(row)[0]),
                churn_probability=float(
                    state.model.predict_proba(row)[0, state.churn_index]
                ),
            )
        except Exception:
            logger.exception("Churn prediction failed")
            raise HTTPException(status_code=500, detail="Prediction failed") from None

    return app


app = create_app()
