"""Restricted HTTPS-tunnel target. No admin, browser API or reset route is proxied."""

import os
import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.post("/actions")
async def actions(request: Request):
    body = await request.body()
    if len(body) > 4096:
        raise HTTPException(413, "Action request too large.")
    async with httpx.AsyncClient(timeout=70, follow_redirects=False) as client:
        try:
            r = await client.post(
                "http://127.0.0.1:"
                + os.getenv("BACKEND_PORT", "8000")
                + "/bridge/actions",
                content=body,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": request.headers.get("Authorization", ""),
                },
            )
        except httpx.HTTPError:
            raise HTTPException(503, "Internal audit service unavailable.")
    return Response(r.content, status_code=r.status_code, media_type="application/json")
