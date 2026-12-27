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

from . import household
from .domain import GrocyHTTP, approve, migrate, prices
from .examples import clear_examples, demo_catalog
from .history import connect, effective, ingest
from .imap import mailbox
from .mail import ZONE
from .portal import PAGE

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def demo_enabled() -> bool:
    return getattr(getattr(app.state, "options", None), "demo_mode", False)


def database_path() -> str:
    path = os.getenv("DATABASE", "history.sqlite")
    return path + ".demo" if demo_enabled() else path


def database():
    with closing(connect(database_path())) as db:
        migrate(db)
        yield db


@app.middleware("http")
async def ingress(request: Request, call_next):
    if request.url.path == "/family/v1" and hasattr(app.state, "options"):
        token = app.state.options.family_token.get_secret_value()
        if len(token) < 32 or not secrets.compare_digest(
            request.headers.get("authorization", "").encode(),
            ("Bearer " + token).encode(),
        ):
            return HTMLResponse(status_code=401)
    elif hasattr(app.state, "options") and (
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
        demo=demo_enabled(),
        imap=bool(
            options
            and not demo_enabled()
            and options.imap_host
            and options.imap_password
            and options.imap_alias
            and options.imap_user
        ),
        grocy=demo_enabled()
        or bool(options and options.grocy_url and options.grocy_key),
    )


worker = Lock()


def run_action(action: str, raw: bytes) -> dict:
    opts = app.state.options
    if action in ("shopping", "simulate"):
        with closing(connect(database_path())) as db:
            migrate(db)
            household.setup(db)
            payload = json.loads(raw)
            if action == "simulate":
                if not opts.demo_mode:
                    raise ValueError
                if payload["action"] in ("state", "receive"):
                    return household.receive_demo(db, opts.store, payload)
                return household.export_demo(db, opts.store, payload)
            household.change(db, payload)
            return {"saved": True}
    if action == "clear-demo":
        if raw != b"clear-demo":
            raise ValueError
        with closing(connect(database_path())) as db:
            return dict(removed=clear_examples(db, opts.store))
    if action in ("grocy", "catalog", "map"):
        if opts.demo_mode:
            catalog = demo_catalog()
            if action == "grocy":
                return dict(
                    products=sum(not p["group"] for p in catalog.values()), demo=True
                )
        else:
            if not opts.grocy_key:
                raise ValueError
            client = GrocyHTTP(opts.grocy_url, opts.grocy_key.get_secret_value())
            with client.client:
                if action == "grocy":
                    return dict(products=len(client.products()))
                catalog = client.catalog()
        if action == "catalog":
            return catalog
        data = json.loads(raw)
        with closing(connect(database_path())) as db:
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
            if not factor.is_finite() or not Decimal("0.000001") <= factor <= 1000000:
                raise ValueError
            item = catalog[product]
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
    path = ":memory:" if action in ("preview", "imap") else database_path()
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
        "shopping",
        "simulate",
    ):
        raise HTTPException(404)
    if request.headers.get("x-grocy-ica") != "1":
        raise HTTPException(403)
    if demo_enabled() and action in ("imap", "sync"):
        raise HTTPException(403)
    if request.headers.get("x-grocy-mode", "normal") != (
        "demo" if demo_enabled() else "normal"
    ):
        raise HTTPException(409)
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
    if view == "shopping":
        household.setup(db)
        return dict(
            items=household.items(db),
            demo=household.milk_demo(db, period()[1]) if demo_enabled() else None,
        )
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


@app.api_route("/family/v1", methods=["GET", "POST"])
def family(
    request: Request,
    payload: dict | None = None,
    db: sqlite3.Connection = Depends(database),
):
    if not hasattr(app.state, "options") or request.url.path != "/family/v1":
        raise HTTPException(404)
    if request.method == "POST":
        if not payload or payload.get("demo") is not demo_enabled():
            raise HTTPException(409)
        household.setup(db)
        try:
            household.change(db, payload)
        except (ValueError, TypeError, KeyError, AttributeError):
            raise HTTPException(409) from None
    return household.summary(db, *period(), demo_enabled())
