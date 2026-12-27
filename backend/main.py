from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from groq import NotFoundError
from pydantic import BaseModel
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", override=True)

from pipeline import run_research_pipeline

app = FastAPI(title="Synth Research API")

# Read allowed origins from env; default to wildcard for local dev
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "*").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import asyncio
from fastapi.responses import JSONResponse

class ResearchRequest(BaseModel):
    query: str


@app.get("/config")
def get_config():
    api_base = os.getenv("API_BASE")

    if not api_base:
        return JSONResponse(
            status_code=500,
            content={"error": "API_BASE environment variable not configured"}
        )

    return JSONResponse({
        "api_base": api_base
    })


@app.post("/research")
async def research(req: ResearchRequest):
    try:
        result = await asyncio.to_thread(run_research_pipeline, req.query)
        return result
    except Exception as e:
        groq_error = e.__cause__
        if isinstance(groq_error, NotFoundError) and isinstance(groq_error.body, dict):
            error_details = groq_error.body.get("error", groq_error.body)
        else:
            error_details = None
        if isinstance(error_details, dict) and error_details.get("code") == "model_not_found":
            return JSONResponse(
                status_code=502,
                content={
                    "error": "groq_model_unavailable",
                    "message": (
                        "Groq could not access the configured model. Set GROQ_MODEL "
                        "to a model available to your Groq project and restart the backend."
                    ),
                },
            )
        return JSONResponse(
            status_code=500,
            content={"error": "pipeline_failed", "message": str(e)}
        )


@app.get("/")
def root():
    return {"status": "running"}
