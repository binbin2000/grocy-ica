"""Private review console and Supervisor-only history import."""

import json
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import date, datetime, timedelta
from decimal import Decimal
from threading import Lock

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from starlette.concurrency import run_in_threadpool

from .domain import GrocyHTTP, approve, migrate, prices
from .examples import clear_examples
from .history import connect, effective, ingest
from .imap import mailbox
from .mail import ZONE
from .portal import PAGE

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def database():
    with closing(connect(os.getenv("DATABASE", "history.sqlite"))) as db:
        migrate(db)
        yield db


@app.middleware("http")
async def ingress(request: Request, call_next):
    if hasattr(app.state, "options") and (
        not request.client or request.client.host != "172.30.32.2"
    ):
        return HTMLResponse(status_code=403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


def auth(creds: HTTPBasicCredentials | None = Depends(HTTPBasic(auto_error=False))):
    if hasattr(app.state, "options"):
        return
    password = os.getenv("ADMIN_PASSWORD", "")
    if (
        not creds
        or not password
        or creds.username != "admin"
        or not secrets.compare_digest(password.encode(), creds.password.encode())
    ):
        raise HTTPException(401, headers={"WWW-Authenticate": "Basic"})


@app.get("/healthz")
def ready(db: sqlite3.Connection = Depends(database)):
    return {"ready": db.execute("pragma user_version").fetchone()[0] == 3}


@app.get("/", response_class=HTMLResponse, dependencies=[Depends(auth)])
def home():
    return PAGE


def period():
    end = datetime.now(ZONE).date()
    return end - timedelta(
        days=getattr(getattr(app.state, "options", None), "history_days", 365) - 1
    ), end


@app.get("/api/v1/overview", dependencies=[Depends(auth)])
def overview(db: sqlite3.Connection = Depends(database)):
    start, end = period()
    orders = effective(db, start, end)
    options = getattr(app.state, "options", None)
    reviews = db.execute(
        "SELECT COUNT(*) FROM messages WHERE outcome LIKE 'review:%'"
    ).fetchone()[0]
    return dict(
        start=start,
        end=end,
        store=getattr(options, "store", ""),
        orders=len(orders),
        net=sum(o["net"] for o in orders),
        reviews=reviews,
        ha=bool(options),
        imap=bool(
            options
            and options.imap_host
            and options.imap_password
            and options.imap_alias
            and options.imap_user
        ),
        grocy=bool(options and options.grocy_url and options.grocy_key),
    )


worker = Lock()


def run_action(action: str, raw: bytes) -> dict:
    opts = app.state.options
    if action == "clear-demo":
        if raw != b"clear-demo":
            raise ValueError
        with closing(connect(os.environ["DATABASE"])) as db:
            return dict(removed=clear_examples(db, opts.store))
    if action in ("grocy", "catalog", "map"):
        if not opts.grocy_key:
            raise ValueError
        client = GrocyHTTP(opts.grocy_url, opts.grocy_key.get_secret_value())
        with client.client:
            if action == "grocy":
                return dict(products=len(client.products()))
            if action == "catalog":
                return client.catalog()
            data = json.loads(raw)
            with closing(connect(os.environ["DATABASE"])) as db:
                migrate(db)
                if not any(
                    o["store"] == opts.store
                    and line.get("ean") == data.get("ean")
                    and (line["name"], line["unit"]) == (data["name"], data["source"])
                    for o in effective(db, *period())
                    for line in o["lines"]
                ):
                    raise ValueError
                product = data["product"]
                factor = Decimal(data["factor"].replace(",", "."))
                if (
                    not factor.is_finite()
                    or not Decimal("0.000001") <= factor <= 1000000
                ):
                    raise ValueError
                item = client.catalog()[product]
                if item["group"] or item != data["expected"]:
                    raise ValueError
                approve(
                    db,
                    {product: item["unit"]},
                    opts.store,
                    data["name"],
                    data["source"],
                    product,
                    factor,
                    data["name"],
                    ean=data.get("ean"),
                )
                return dict(saved=True)
    start, end = period()
    path = ":memory:" if action in ("preview", "imap") else os.environ["DATABASE"]
    with closing(connect(path)) as db:
        if action in ("preview", "save"):
            results = [ingest(db, raw, start, end, opts.store)]
        else:
            results = mailbox(
                db,
                opts.mailbox(),
                folder=opts.imap_folder,
                start=start,
                end=end,
                store=opts.store,
                sender=opts.imap_sender,
            )
        counts = dict(count=0, review=0, outside=0, new=0)
        for result in results:
            counts["count"] += 1
            status = result["outcome"]
            if status.startswith("review:"):
                counts["review"] += 1
            elif status == "outside":
                counts["outside"] += 1
            elif status != "duplicate":
                counts["new"] += 1
        return counts


@app.post("/api/v1/{action}", dependencies=[Depends(auth)])
async def action_handler(action: str, request: Request):
    if not hasattr(app.state, "options") or action not in (
        "preview",
        "save",
        "imap",
        "sync",
        "grocy",
        "catalog",
        "map",
        "clear-demo",
    ):
        raise HTTPException(404)
    if request.headers.get("x-grocy-ica") != "1":
        raise HTTPException(403)
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > 2_000_000:
            raise HTTPException(413)
        data.extend(chunk)
    if not worker.acquire(False):
        raise HTTPException(409)
    try:
        return await run_in_threadpool(run_action, action, bytes(data))
    except Exception:
        raise HTTPException(502, "Anslutningen eller importen misslyckades.") from None
    finally:
        worker.release()


@app.get("/api/v1/{view}", dependencies=[Depends(auth)])
def report(view: str, db: sqlite3.Connection = Depends(database)):
    if view == "receipts":
        return sorted(
            effective(db, *period()), key=lambda order: order["day"], reverse=True
        )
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


@app.get("/examples/{kind}.eml", dependencies=[Depends(auth)])
def sample(kind: str):
    from fastapi.responses import Response

    from .examples import example

    if kind not in ("receipt", "correction", "review", "aliases"):
        raise HTTPException(404)
    return Response(
        example(kind),
        media_type="message/rfc822",
        headers={"Content-Disposition": f'attachment; filename="{kind}.eml"'},
    )
