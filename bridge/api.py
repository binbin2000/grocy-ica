"""Private, read-only review console."""

import os
import secrets
import sqlite3
from contextlib import closing
from datetime import date

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from .domain import migrate, prices
from .history import connect

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def database():
    with closing(connect(os.getenv("DATABASE", "history.sqlite"))) as db:
        migrate(db)
        yield db


def auth(creds: HTTPBasicCredentials = Depends(HTTPBasic())):
    password = os.getenv("ADMIN_PASSWORD", "")
    if (
        not password
        or creds.username != "admin"
        or not secrets.compare_digest(password.encode(), creds.password.encode())
    ):
        raise HTTPException(401, headers={"WWW-Authenticate": "Basic"})


@app.get("/healthz")
def ready(db: sqlite3.Connection = Depends(database)):
    return {"ready": db.execute("pragma user_version").fetchone()[0] == 2}


@app.get("/", response_class=HTMLResponse, dependencies=[Depends(auth)])
def home():
    return """<!doctype html><html lang="sv"><meta charset="utf-8"><title>Inköp</title>
    <style>body{font:18px system-ui;max-width:65rem;margin:5% auto;padding:1rem}
    button{padding:.75rem;margin:.25rem}pre{white-space:pre-wrap}</style>
    <h1>Inköpshistorik</h1><p>Skrivskyddad översikt · Externa skrivningar avstängda</p>
    <button data-view="imports">Importavvikelser</button><button data-view="mappings">Produktkopplingar</button>
    <button data-view="prices">Priser i öre</button><button data-view="suggestions">Förslag</button>
    <button data-view="operations">Åtgärder</button><pre></pre>
    <script>for(const b of document.querySelectorAll('button'))b.onclick=async()=>{
    const r=await fetch('/api/v1/'+b.dataset.view)
    document.querySelector('pre').textContent=r.ok?JSON.stringify(await r.json(),null,2):'Kunde inte läsa data'
    }</script></html>"""


@app.get("/api/v1/{view}", dependencies=[Depends(auth)])
def report(view: str, db: sqlite3.Connection = Depends(database)):
    if view == "prices":
        return prices(db, date.min, date.max)
    queries = {
        "imports": "SELECT outcome,count(*) AS antal FROM messages WHERE outcome LIKE 'review:%' GROUP BY outcome",
        "mappings": "SELECT * FROM mappings",
        "suggestions": "SELECT * FROM suggestions",
        "operations": "SELECT rowid,state,payload FROM operations",
    }
    if view not in queries:
        raise HTTPException(404)
    return [dict(row) for row in db.execute(queries[view])]
