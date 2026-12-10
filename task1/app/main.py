import asyncio
import logging
import sqlite3
import xml.etree.ElementTree as ET
from contextlib import asynccontextmanager, suppress
from typing import Any

import anthropic
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .brain import answer_question, connect, resolve_ticket, sync_sitemap


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)


class ResolutionRequest(BaseModel):
    answer: str = Field(min_length=5, max_length=8000)


async def daily_sync() -> None:
    while True:
        await asyncio.sleep(24 * 60 * 60)
        try:
            result = await sync_sitemap()
            logging.getLogger(__name__).info("Daily help-center sync completed: %s", result)
        except (anthropic.APIError, httpx.HTTPError, RuntimeError, ValueError, sqlite3.Error, ET.ParseError):
            logging.getLogger(__name__).exception("Daily help-center sync failed")


@asynccontextmanager
async def lifespan(_: FastAPI):
    db = connect()
    db.close()
    task = asyncio.create_task(daily_sync())
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="AI Tech Consultant - Knowledge Brain", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["content-type"],
)


@app.get("/")
def home() -> FileResponse:
    from pathlib import Path
    return FileResponse(Path(__file__).resolve().parents[2] / "web" / "index.html")


@app.get("/health")
def health() -> dict[str, Any]:
    db = connect()
    try:
        count = db.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
    finally:
        db.close()
    return {"status": "ok", "indexed_articles": count}


@app.post("/api/ask")
async def ask(request: AskRequest) -> dict[str, Any]:
    try:
        return await answer_question(request.question.strip())
    except (anthropic.APIError, httpx.HTTPError, RuntimeError, ValueError, sqlite3.Error) as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post("/api/sync")
async def sync() -> dict[str, int]:
    try:
        return await sync_sitemap()
    except (httpx.HTTPError, RuntimeError, ValueError, ET.ParseError, sqlite3.Error) as exc:
        raise HTTPException(status_code=502, detail=f"Help-center sync failed: {exc}") from exc


@app.get("/api/tickets")
def tickets() -> list[dict[str, Any]]:
    db = connect()
    try:
        rows = db.execute("SELECT id,question,status,created_at FROM tickets ORDER BY id DESC LIMIT 100").fetchall()
        return [dict(row) for row in rows]
    finally:
        db.close()


@app.post("/api/tickets/{ticket_id}/resolve")
def resolve(ticket_id: int, request: ResolutionRequest) -> dict[str, str]:
    try:
        resolve_ticket(ticket_id, request.answer)
        return {"status": "resolved"}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
