import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import httpx
from pydantic import BaseModel, Field

from .config import DATA_DIR, DATABASE_PATH, SESSION_DAYS, COOKIE_SECURE
from .database import connect, initialise
from .security import verify_password, new_session_token, token_hash, encrypt_value, decrypt_value

app = FastAPI(title="MediaHub API", docs_url=None, redoc_url=None)
SESSION_COOKIE = "mediahub_session"
CSRF_COOKIE = "mediahub_csrf"
LOGIN_ATTEMPTS = {}

class LoginBody(BaseModel):
    password: str = Field(min_length=1, max_length=256)

class ServiceBody(BaseModel):
    url: str = Field(default="", max_length=500)
    api_key: str = Field(default="", max_length=1000)
    username: str = Field(default="", max_length=200)
    password: str = Field(default="", max_length=1000)
    token: str = Field(default="", max_length=1000)

SERVICE_NAMES = {"sonarr", "radarr", "qbittorrent", "seerr", "plex", "jellyfin"}
SECRET_FIELDS = {"api_key", "password", "token"}

@app.on_event("startup")
def startup():
    initialise()

def _session(request: Request):
    token = request.cookies.get(SESSION_COOKIE, "")
    if not token:
        return None
    with connect() as db:
        row = db.execute("SELECT csrf_token, expires_at FROM sessions WHERE token_hash=?", (token_hash(token),)).fetchone()
    if not row:
        return None
    try:
        expiry = datetime.fromisoformat(row["expires_at"])
    except ValueError:
        return None
    if expiry <= datetime.now(timezone.utc):
        with connect() as db:
            db.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash(token),))
        return None
    return {"csrf": row["csrf_token"]}

def require_session(request: Request):
    session = _session(request)
    if not session:
        raise HTTPException(401, "Please sign in")
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        supplied = request.headers.get("X-CSRF-Token", "")
        if not supplied or not secrets.compare_digest(supplied, session["csrf"]):
            raise HTTPException(403, "CSRF validation failed")
    return session

@app.get("/api/health")
def health():
    return {"status": "ok", "database": DATABASE_PATH.exists()}

@app.get("/api/auth/status")
def auth_status():
    with connect() as db:
        configured = db.execute("SELECT 1 FROM app_user WHERE id=1").fetchone() is not None
    return {"password_configured": configured}

@app.post("/api/auth/login")
def login(body: LoginBody, request: Request, response: Response):
    ip = request.client.host if request.client else "unknown"
    now = datetime.now(timezone.utc)
    recent = [t for t in LOGIN_ATTEMPTS.get(ip, []) if now - t < timedelta(minutes=10)]
    if len(recent) >= 8:
        raise HTTPException(429, "Too many sign-in attempts. Try again in 10 minutes.")
    with connect() as db:
        row = db.execute("SELECT password_hash FROM app_user WHERE id=1").fetchone()
    if not row:
        raise HTTPException(503, "First-run setup is required on the Ubuntu server.")
    if not verify_password(body.password, row["password_hash"]):
        recent.append(now)
        LOGIN_ATTEMPTS[ip] = recent
        raise HTTPException(401, "Incorrect password")
    LOGIN_ATTEMPTS.pop(ip, None)
    token = new_session_token()
    csrf = secrets.token_urlsafe(32)
    expiry = now + timedelta(days=SESSION_DAYS)
    with connect() as db:
        db.execute("INSERT INTO sessions (token_hash, csrf_token, expires_at) VALUES (?, ?, ?)",
                   (token_hash(token), csrf, expiry.isoformat()))
    response.set_cookie(SESSION_COOKIE, token, max_age=SESSION_DAYS*86400, httponly=True,
                        secure=COOKIE_SECURE, samesite="strict", path="/")
    response.set_cookie(CSRF_COOKIE, csrf, max_age=SESSION_DAYS*86400, httponly=False,
                        secure=COOKIE_SECURE, samesite="strict", path="/")
    return {"authenticated": True, "csrf_token": csrf}

@app.get("/api/auth/me")
def me(session=Depends(require_session)):
    return {"authenticated": True, "csrf_token": session["csrf"]}

@app.post("/api/auth/logout")
def logout(request: Request, response: Response, session=Depends(require_session)):
    token = request.cookies.get(SESSION_COOKIE, "")
    with connect() as db:
        db.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash(token),))
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")
    return {"authenticated": False}

def _read_service(service: str):
    with connect() as db:
        row = db.execute("SELECT encrypted_json FROM service_settings WHERE service=?", (service,)).fetchone()
    if not row:
        return {}
    return json.loads(decrypt_value(row["encrypted_json"]))

def _public_service(service: str):
    values = _read_service(service)
    result = {"url": values.get("url", ""), "username": values.get("username", "")}
    for key in SECRET_FIELDS:
        value = values.get(key, "")
        result[key + "_configured"] = bool(value)
        result[key + "_masked"] = ("••••••••" if value else "")
    result["configured"] = bool(values.get("url"))
    return result

@app.get("/api/settings/services")
def get_services(session=Depends(require_session)):
    return {name: _public_service(name) for name in sorted(SERVICE_NAMES)}

@app.put("/api/settings/services/{service}")
def save_service(service: str, body: ServiceBody, session=Depends(require_session)):
    service = service.lower()
    if service not in SERVICE_NAMES:
        raise HTTPException(404, "Unknown service")
    url = body.url.strip().rstrip("/")
    if url:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
            raise HTTPException(400, "Enter a valid http:// or https:// service URL without embedded credentials.")
    previous = _read_service(service)
    values = {"url": url, "username": body.username.strip()}
    for key in SECRET_FIELDS:
        incoming = getattr(body, key)
        values[key] = incoming if incoming else previous.get(key, "")
    encrypted = encrypt_value(json.dumps(values))
    with connect() as db:
        db.execute("""INSERT INTO service_settings(service, encrypted_json, updated_at)
                      VALUES (?, ?, CURRENT_TIMESTAMP)
                      ON CONFLICT(service) DO UPDATE SET encrypted_json=excluded.encrypted_json,
                      updated_at=CURRENT_TIMESTAMP""", (service, encrypted))
    return _public_service(service)


@app.post("/api/settings/services/{service}/test")
async def test_service(service: str, body: ServiceBody, session=Depends(require_session)):
    service = service.lower()
    if service not in SERVICE_NAMES:
        raise HTTPException(404, "Unknown service")
    values = _read_service(service)
    values["url"] = body.url.strip().rstrip("/") or values.get("url", "")
    values["username"] = body.username.strip() or values.get("username", "")
    for key in SECRET_FIELDS:
        incoming = getattr(body, key)
        if incoming:
            values[key] = incoming
    base = values.get("url", "").rstrip("/")
    if not base:
        raise HTTPException(400, "Save a server URL first")
    timeout = httpx.Timeout(8.0, connect=4.0)
    try:
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, trust_env=False) as client:
            if service in {"sonarr", "radarr"}:
                if not values.get("api_key"):
                    raise HTTPException(400, "Save the API key first")
                response = await client.get(base + "/api/v3/system/status", headers={"X-Api-Key": values["api_key"]})
            elif service == "seerr":
                if not values.get("api_key"):
                    raise HTTPException(400, "Save the API key first")
                response = await client.get(base + "/api/v1/status", headers={"X-Api-Key": values["api_key"]})
            elif service == "qbittorrent":
                if not values.get("username") or not values.get("password"):
                    raise HTTPException(400, "Save the qBittorrent username and password first")
                login = await client.post(base + "/api/v2/auth/login", data={"username": values["username"], "password": values["password"]})
                if login.status_code != 200 or login.text.strip() != "Ok.":
                    raise HTTPException(502, "qBittorrent rejected the login details")
                response = await client.get(base + "/api/v2/app/version")
            elif service == "plex":
                if not values.get("token"):
                    raise HTTPException(400, "Save the Plex token first")
                response = await client.get(base + "/identity", params={"X-Plex-Token": values["token"]})
            else:
                if not values.get("api_key"):
                    raise HTTPException(400, "Save the Jellyfin API key first")
                response = await client.get(base + "/System/Info", params={"api_key": values["api_key"]})
            if response.status_code < 200 or response.status_code >= 300:
                raise HTTPException(502, f"{service.title()} returned HTTP {response.status_code}")
            return {"connected": True, "message": "Connection successful"}
    except HTTPException:
        raise
    except httpx.TimeoutException:
        raise HTTPException(504, "Connection timed out. Check the address and that the service is running.")
    except httpx.HTTPError:
        raise HTTPException(502, "Could not reach the service. Check its address and network access.")

@app.delete("/api/settings/services/{service}")
def clear_service(service: str, session=Depends(require_session)):
    service = service.lower()
    if service not in SERVICE_NAMES:
        raise HTTPException(404, "Unknown service")
    with connect() as db:
        db.execute("DELETE FROM service_settings WHERE service=?", (service,))
    return {"saved": True}



# Live service data API
async def _arr_get(client, service, path, params=None):
    values = _read_service(service)
    base = values.get("url", "").rstrip("/")
    key = values.get("api_key", "")
    if not base or not key:
        raise HTTPException(424, f"{service.title()} is not configured")
    try:
        response = await client.get(base + path, params=params, headers={"X-Api-Key": key})
        response.raise_for_status()
        return response.json()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f"{service.title()} returned HTTP {exc.response.status_code}")
    except httpx.RequestError:
        raise HTTPException(502, f"Could not reach {service.title()}")

async def _qb_get(client, path, params=None):
    values = _read_service("qbittorrent")
    base = values.get("url", "").rstrip("/")
    if not base or not values.get("username") or not values.get("password"):
        raise HTTPException(424, "qBittorrent is not configured")
    try:
        login = await client.post(base + "/api/v2/auth/login",
            data={"username": values["username"], "password": values["password"]})
        if login.status_code != 200 or login.text.strip() != "Ok.":
            raise HTTPException(502, "qBittorrent login failed")
        response = await client.get(base + path, params=params, cookies=login.cookies)
        response.raise_for_status()
        return response.json() if response.content else {}
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f"qBittorrent returned HTTP {exc.response.status_code}")
    except httpx.RequestError:
        raise HTTPException(502, "Could not reach qBittorrent")

@app.get("/api/library/movies")
async def live_movies(session=Depends(require_session)):
    async with httpx.AsyncClient(timeout=10, follow_redirects=True, trust_env=False) as client:
        rows = await _arr_get(client, "radarr", "/api/v3/movie")
    return [{"id": x.get("id"), "title": x.get("title", "Untitled"), "year": x.get("year"),
             "status": "Downloaded" if x.get("hasFile") else ("Monitored" if x.get("monitored") else "Unmonitored"),
             "overview": x.get("overview", ""), "poster": next((i.get("remoteUrl") for i in x.get("images", []) if i.get("coverType") == "poster"), None),
             "hasFile": bool(x.get("hasFile")), "type": "Movie"} for x in rows]

@app.get("/api/library/series")
async def live_series(session=Depends(require_session)):
    async with httpx.AsyncClient(timeout=10, follow_redirects=True, trust_env=False) as client:
        rows = await _arr_get(client, "sonarr", "/api/v3/series")
    return [{"id": x.get("id"), "title": x.get("title", "Untitled"), "year": x.get("year"),
             "status": x.get("status", "Unknown"), "overview": x.get("overview", ""),
             "poster": next((i.get("remoteUrl") for i in x.get("images", []) if i.get("coverType") == "poster"), None),
             "episodeFileCount": x.get("statistics", {}).get("episodeFileCount", 0),
             "episodeCount": x.get("statistics", {}).get("episodeCount", 0), "type": "TV"} for x in rows]

@app.get("/api/calendar")
async def live_calendar(start: str, end: str, session=Depends(require_session)):
    async with httpx.AsyncClient(timeout=10, follow_redirects=True, trust_env=False) as client:
        tv = await _arr_get(client, "sonarr", "/api/v3/calendar", {"start": start, "end": end, "includeSeries": "true"})
        movies = await _arr_get(client, "radarr", "/api/v3/calendar", {"start": start, "end": end, "includeMovie": "true"})
    items = []
    for x in tv:
        series = x.get("series", {})
        items.append({"title": series.get("title", "TV episode"), "date": x.get("airDateUtc") or x.get("airDate"),
                      "detail": f"S{x.get('seasonNumber', 0):02}E{x.get('episodeNumber', 0):02} · {x.get('title', '')}",
                      "kind": "tv", "status": x.get("hasFile") and "Downloaded" or "Upcoming"})
    for x in movies:
        items.append({"title": x.get("title", "Movie"), "date": x.get("digitalRelease") or x.get("physicalRelease") or x.get("inCinemas"),
                      "detail": "Movie release", "kind": "movie", "status": "Downloaded" if x.get("hasFile") else "Upcoming"})
    return sorted(items, key=lambda x: x.get("date") or "")

@app.get("/api/downloads")
async def live_downloads(session=Depends(require_session)):
    async with httpx.AsyncClient(timeout=10, follow_redirects=True, trust_env=False) as client:
        rows = await _qb_get(client, "/api/v2/torrents/info")
        transfer = await _qb_get(client, "/api/v2/transfer/info")
    return {"items": [{"hash": x.get("hash"), "name": x.get("name"), "progress": round(float(x.get("progress", 0))*100),
                       "state": x.get("state"), "size": x.get("size", 0), "downloaded": x.get("downloaded", 0),
                       "dlspeed": x.get("dlspeed", 0), "upspeed": x.get("upspeed", 0), "eta": x.get("eta")} for x in rows],
            "download_speed": transfer.get("dl_info_speed", 0), "upload_speed": transfer.get("up_info_speed", 0)}

@app.get("/api/dashboard/summary")
async def dashboard_summary(session=Depends(require_session)):
    results = {}
    async with httpx.AsyncClient(timeout=10, follow_redirects=True, trust_env=False) as client:
        for service, path in (("radarr", "/api/v3/movie"), ("sonarr", "/api/v3/series")):
            try:
                results[service] = await _arr_get(client, service, path)
            except HTTPException as exc:
                results[service] = {"error": exc.detail}
        try:
            downloads = await _qb_get(client, "/api/v2/torrents/info")
            transfer = await _qb_get(client, "/api/v2/transfer/info")
            results["qbittorrent"] = {"count": len(downloads), "active": sum(1 for x in downloads if x.get("dlspeed", 0) or x.get("upspeed", 0)),
                                      "speed": transfer.get("dl_info_speed", 0)}
        except HTTPException as exc:
            results["qbittorrent"] = {"error": exc.detail}
    return {"movies": len(results["radarr"]) if isinstance(results.get("radarr"), list) else None,
            "series": len(results["sonarr"]) if isinstance(results.get("sonarr"), list) else None,
            "downloads": results["qbittorrent"], "errors": {k: v["error"] for k, v in results.items() if isinstance(v, dict) and "error" in v}}

# Serve the compiled React app from the same origin as the API.
DIST_DIR = Path(__file__).resolve().parent.parent / "dist"
if DIST_DIR.exists():
    assets = DIST_DIR / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}")
    def frontend(full_path: str):
        candidate = (DIST_DIR / full_path).resolve()
        if full_path and candidate.is_file() and DIST_DIR.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")
