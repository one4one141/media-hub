#!/usr/bin/env python3
"""Apply the TMDB artwork integration to an existing MediaHub checkout."""
from pathlib import Path

backend = Path("backend/main.py")
frontend = Path("src/main.jsx")
styles = Path("src/style.css")
b = backend.read_text()
f = frontend.read_text()
c = styles.read_text()

def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one match for {label}; found {count}. No files changed.")
    return source.replace(old, new, 1)

# Backend: TMDB uses an API key only; it does not need a server URL.
b2 = replace_once(b,
'SERVICE_NAMES = {"sonarr", "radarr", "qbittorrent", "seerr", "plex", "jellyfin"}',
'SERVICE_NAMES = {"sonarr", "radarr", "qbittorrent", "seerr", "plex", "jellyfin", "tmdb"}',
'service registry')
b2 = replace_once(b2,
'    result["configured"] = bool(values.get("url"))',
'    result["configured"] = bool(values.get("api_key")) if service == "tmdb" else bool(values.get("url"))',
'TMDB configured flag')
b2 = replace_once(b2,
'    if url:\n        parsed = urlparse(url)',
'    if service == "tmdb":\n        url = ""\n    if url:\n        parsed = urlparse(url)',
'TMDB URL handling')
b2 = replace_once(b2,
'    base = values.get("url", "").rstrip("/")\n    if not base:\n        raise HTTPException(400, "Save a server URL first")',
'''    base = values.get("url", "").rstrip("/")
    if service == "tmdb":
        if not values.get("api_key"):
            raise HTTPException(400, "Enter your TMDB API key first")
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=4.0), trust_env=False) as client:
                response = await client.get("https://api.themoviedb.org/3/configuration", params={"api_key": values["api_key"]})
                response.raise_for_status()
            return {"connected": True, "message": "TMDB connection successful"}
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (401, 403):
                raise HTTPException(400, "TMDB rejected the API key. Check that you copied the API key correctly.")
            raise HTTPException(502, f"TMDB returned HTTP {exc.response.status_code}")
        except httpx.RequestError:
            raise HTTPException(502, "Could not reach TMDB. Check the Ubuntu server's internet connection.")
    if not base:
        raise HTTPException(400, "Save a server URL first")''',
'TMDB connection test')
# Add poster endpoint before the live data API section.
b2 = replace_once(b2,
'# Live service data API',
'''# TMDB poster proxy: downloads artwork once and serves it from the local cache.
import hashlib

@app.get("/api/tmdb/poster")
async def tmdb_poster(title: str, kind: str = "movie", year: int | None = None, session=Depends(require_session)):
    if kind not in {"movie", "tv"}:
        raise HTTPException(400, "Invalid media type")
    values = _read_service("tmdb")
    api_key = values.get("api_key", "")
    if not api_key:
        raise HTTPException(424, "TMDB is not configured")
    cache_dir = DATA_DIR / "tmdb-posters"
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_key = hashlib.sha256(f"{kind}|{title}|{year or ''}".encode()).hexdigest()
    cached = cache_dir / f"{cache_key}.jpg"
    if cached.is_file():
        return FileResponse(cached, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=604800"})
    endpoint = "tv" if kind == "tv" else "movie"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(12.0, connect=5.0), follow_redirects=True, trust_env=False) as client:
            response = await client.get(f"https://api.themoviedb.org/3/search/{endpoint}",
                params={"api_key": api_key, "query": title, **({"year": year} if year and kind == "movie" else {"first_air_date_year": year} if year else {})})
            response.raise_for_status()
            results = response.json().get("results", [])
            if not results or not results[0].get("poster_path"):
                raise HTTPException(404, "No TMDB poster found")
            image = await client.get("https://image.tmdb.org/t/p/w500" + results[0]["poster_path"])
            image.raise_for_status()
            cached.write_bytes(image.content)
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f"TMDB returned HTTP {exc.response.status_code}")
    except httpx.RequestError:
        raise HTTPException(502, "Could not retrieve artwork from TMDB")
    return FileResponse(cached, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=604800"})


# Live service data API''',
'TMDB poster endpoint')

# Frontend: add the integration to Settings and tailor its editor.
f2 = replace_once(f,
"{name:'Seerr',desc:'Discover and manage movie and TV requests',icon:Clapperboard,tag:'Requests'},",
"{name:'Seerr',desc:'Discover and manage movie and TV requests',icon:Clapperboard,tag:'Requests'},{name:'TMDB',desc:'Movie and TV posters, descriptions and artwork',icon:Film,tag:'Artwork'},",
'TMDB settings card')
f2 = replace_once(f2,
'<label>Server URL</label><input className="modal-input" type="url" placeholder="http://192.168.0.x:port" value={serviceForm.url} onChange={e=>setServiceForm(v=>({...v,url:e.target.value}))}/>{serviceEditor===\'qBittorrent\'?',
'{serviceEditor!==\'TMDB\'&&<><label>Server URL</label><input className="modal-input" type="url" placeholder="http://192.168.0.x:port" value={serviceForm.url} onChange={e=>setServiceForm(v=>({...v,url:e.target.value}))}/></>}{serviceEditor===\'qBittorrent\'?',
'TMDB URL field')
f2 = replace_once(f2,
'<label>{serviceEditor===\'Plex\'?\'Token\':\'API key\'}</label>',
'<label>{serviceEditor===\'Plex\'?\'Token\':serviceEditor===\'TMDB\'?\'TMDB API key\':\'API key\'}</label>',
'TMDB credential label')
f2 = replace_once(f2,
'const MediaCard = ({ item }) => <div className="media-card"><div className="poster-wrap"><Poster item={item}/>',
'''const MediaCard = ({ item }) => <div className="media-card"><div className="poster-wrap">{item.poster ? <img className="tmdb-poster" src={item.poster} alt={item.title + " poster"} loading="lazy" onError={e=>{e.currentTarget.style.display="none"}}/> : <Poster item={item}/>}''',
'poster image rendering')
f2 = replace_once(f2,
"setMovies(movieResult.value.map(x => ({...x, genre:'', rating:'—', color:'sand', type:'Movie'})))",
"setMovies(movieResult.value.map(x => ({...x, poster:x.poster || '/api/tmdb/poster?kind=movie&title='+encodeURIComponent(x.title)+'&year='+(x.year||''), genre:'', rating:'—', color:'sand', type:'Movie'})))",
'movie poster URL')
f2 = replace_once(f2,
"setShows(showResult.value.map(x => ({...x, genre:'', rating:'—', color:'green', type:'TV'})))",
"setShows(showResult.value.map(x => ({...x, poster:x.poster || '/api/tmdb/poster?kind=tv&title='+encodeURIComponent(x.title)+'&year='+(x.year||''), genre:'', rating:'—', color:'green', type:'TV'})))",
'TV poster URL')

c2 = c + "\n/* TMDB artwork */\n.tmdb-poster{display:block;width:100%;height:190px;object-fit:cover;border-radius:9px;background:#182431}\n"
backend.write_text(b2)
frontend.write_text(f2)
styles.write_text(c2)
print("TMDB integration patched successfully.")
print("Next: run npm build and Python compile checks before restarting.")
