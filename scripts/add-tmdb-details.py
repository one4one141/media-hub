#!/usr/bin/env python3
"""Add cached TMDB detail lookups and a title-details modal to MediaHub."""
from pathlib import Path

backend = Path("backend/main.py")
frontend = Path("src/main.jsx")
styles = Path("src/style.css")
b, f, c = backend.read_text(), frontend.read_text(), styles.read_text()

def once(src, old, new, label):
    n = src.count(old)
    if n != 1:
        raise SystemExit(f"Expected one match for {label}; found {n}. No files changed.")
    return src.replace(old, new, 1)

# Backend: detail data and backdrop images are cached on the Ubuntu host.
backend_addition = r'''
# TMDB title details: cache metadata and backdrop artwork locally for LAN/offline use.
import re

@app.get("/api/tmdb/details")
async def tmdb_details(title: str, kind: str = "movie", year: int | None = None, session=Depends(require_session)):
    if kind not in {"movie", "tv"}:
        raise HTTPException(400, "Invalid media type")
    values = _read_service("tmdb")
    api_key = values.get("api_key", "")
    if not api_key:
        raise HTTPException(424, "TMDB is not configured")
    cache_dir = DATA_DIR / "tmdb-details"
    backdrop_dir = DATA_DIR / "tmdb-backdrops"
    cache_dir.mkdir(parents=True, exist_ok=True)
    backdrop_dir.mkdir(parents=True, exist_ok=True)
    cache_key = hashlib.sha256(f"{kind}|{title}|{year or ''}".encode()).hexdigest()
    cached = cache_dir / f"{cache_key}.json"
    if cached.is_file():
        try:
            return json.loads(cached.read_text())
        except (OSError, json.JSONDecodeError):
            cached.unlink(missing_ok=True)
    endpoint = "tv" if kind == "tv" else "movie"
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15.0, connect=5.0), follow_redirects=True, trust_env=False) as client:
            search_response = await client.get(f"https://api.themoviedb.org/3/search/{endpoint}",
                params={"api_key": api_key, "query": title, **({"year": year} if year and kind == "movie" else {"first_air_date_year": year} if year else {})})
            search_response.raise_for_status()
            results = search_response.json().get("results", [])
            if not results:
                raise HTTPException(404, "No matching TMDB title found")
            result = results[0]
            detail_response = await client.get(f"https://api.themoviedb.org/3/{endpoint}/{result['id']}",
                params={"api_key": api_key, "append_to_response": "credits,videos"})
            detail_response.raise_for_status()
            data = detail_response.json()
            backdrop_url = None
            backdrop_path = data.get("backdrop_path")
            if backdrop_path:
                image_response = await client.get("https://image.tmdb.org/t/p/w1280" + backdrop_path)
                image_response.raise_for_status()
                (backdrop_dir / f"{cache_key}.jpg").write_bytes(image_response.content)
                backdrop_url = f"/api/tmdb/backdrop?key={cache_key}"
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, f"TMDB returned HTTP {exc.response.status_code}")
    except httpx.RequestError:
        raise HTTPException(502, "Could not retrieve title details from TMDB")
    credits = data.get("credits", {}).get("cast", [])
    videos = data.get("videos", {}).get("results", [])
    trailer = next((v.get("key") for v in videos if v.get("site") == "YouTube" and v.get("type") == "Trailer"), None)
    payload = {
        "title": data.get("title") or data.get("name") or title,
        "overview": data.get("overview") or "No synopsis is available.",
        "year": (data.get("release_date") or data.get("first_air_date") or "")[:4],
        "release_date": data.get("release_date") or data.get("first_air_date") or "",
        "rating": data.get("vote_average"),
        "vote_count": data.get("vote_count", 0),
        "genres": [g.get("name") for g in data.get("genres", [])],
        "runtime": data.get("runtime"),
        "seasons": data.get("number_of_seasons"),
        "episodes": data.get("number_of_episodes"),
        "status": data.get("status"),
        "backdrop": backdrop_url,
        "cast": [{"name": p.get("name"), "character": p.get("character"), "profile": ("https://image.tmdb.org/t/p/w185" + p["profile_path"]) if p.get("profile_path") else None} for p in credits[:8]],
        "trailer": trailer,
    }
    cached.write_text(json.dumps(payload))
    return payload


@app.get("/api/tmdb/backdrop")
async def tmdb_backdrop(key: str, session=Depends(require_session)):
    if not re.fullmatch(r"[a-f0-9]{64}", key):
        raise HTTPException(400, "Invalid artwork key")
    path = DATA_DIR / "tmdb-backdrops" / f"{key}.jpg"
    if not path.is_file():
        raise HTTPException(404, "Backdrop not cached")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=604800"})


'''
b2 = once(b, "# Live service data API", backend_addition + "# Live service data API", "TMDB details API")

# Frontend: selectable cards open a detail panel and fetch the cached API response.
f2 = once(f,
"  const [coverSize, setCoverSize] = useState(() => {",
"  const [selectedMedia, setSelectedMedia] = useState(null)\n  const [mediaDetails, setMediaDetails] = useState(null)\n  const [detailsLoading, setDetailsLoading] = useState(false)\n  const [coverSize, setCoverSize] = useState(() => {",
"media detail state")
f2 = once(f2,
"  const signIn = async (event) => {",
"""  const openMediaDetails = async (item) => {
    setSelectedMedia(item); setMediaDetails(null); setDetailsLoading(true)
    try {
      const kind = item.type === 'TV' ? 'tv' : 'movie'
      const params = new URLSearchParams({title:item.title,kind})
      if (item.year) params.set('year', String(item.year))
      const response = await fetch('/api/tmdb/details?' + params.toString())
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not load title details')
      setMediaDetails(data)
    } catch (error) { notify(error.message) }
    finally { setDetailsLoading(false) }
  }
  const signIn = async (event) => {""",
"open details handler")
f2 = once(f2,
'const MediaCard = ({ item }) => <div className="media-card"><div className="poster-wrap">',
'const MediaCard = ({ item }) => <div className="media-card media-card-clickable" role="button" tabIndex={0} onClick={()=>openMediaDetails(item)} onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();openMediaDetails(item)}}}><div className="poster-wrap">',
"clickable media card")
# Keep the playback control from opening the details modal twice.
f2 = once(f2,
'onClick={() => notify(\'Playback will be available when Plex or Jellyfin is connected\')}',
'onClick={e => {e.stopPropagation();notify(\'Playback will be available when Plex or Jellyfin is connected\')}}',
"quick play click")
# Add the detail overlay immediately before the service editor.
f2 = once(f2,
'  const serviceModalUI = serviceEditor &&',
'''  const mediaDetailsUI = selectedMedia && <div className="modal-backdrop details-backdrop" onClick={()=>setSelectedMedia(null)}><section className="media-details-modal" role="dialog" aria-modal="true" aria-label={selectedMedia.title + " details"} onClick={e=>e.stopPropagation()}><button className="modal-close details-close" onClick={()=>setSelectedMedia(null)}><X/></button>{mediaDetails?.backdrop && <img className="details-backdrop-image" src={mediaDetails.backdrop} alt="" />}{detailsLoading ? <div className="details-loading">Loading title information…</div> : mediaDetails && <div className="details-content"><div className="details-eyebrow">{selectedMedia.type === 'TV' ? 'TV SERIES' : 'MOVIE'} {mediaDetails.year && ' · ' + mediaDetails.year}</div><h2>{mediaDetails.title}</h2><div className="details-meta">{mediaDetails.rating != null && <span className="details-rating">★ {Number(mediaDetails.rating).toFixed(1)} <small>TMDB</small></span>}{mediaDetails.runtime && <span>{mediaDetails.runtime} min</span>}{mediaDetails.seasons != null && <span>{mediaDetails.seasons} seasons · {mediaDetails.episodes} episodes</span>}{mediaDetails.status && <span>{mediaDetails.status}</span>}</div><div className="details-genres">{mediaDetails.genres.map(g=><span key={g}>{g}</span>)}</div><h3>Overview</h3><p className="details-overview">{mediaDetails.overview}</p>{mediaDetails.cast.length>0 && <><h3>Cast</h3><div className="details-cast">{mediaDetails.cast.map((person,i)=><div className="details-cast-person" key={person.name+i}>{person.profile ? <img src={person.profile} alt="" loading="lazy"/> : <div className="cast-placeholder">{person.name?.slice(0,1)}</div>}<strong>{person.name}</strong><span>{person.character}</span></div>)}</div></>}{mediaDetails.trailer && <a className="details-trailer" href={"https://www.youtube.com/watch?v="+mediaDetails.trailer} target="_blank" rel="noreferrer">Watch trailer <ArrowRight size={15}/></a>}<div className="details-attribution">Movie and TV information provided by TMDB.</div></div>}</section></div>
  const serviceModalUI = serviceEditor &&''',
"details modal UI")
f2 = once(f2,
'{serviceModalUI}{toast&&',
'{mediaDetailsUI}{serviceModalUI}{toast&&',
"render details modal")

c2 = c + """

/* TMDB title details */
.media-card-clickable { cursor: pointer; }
.media-card-clickable:focus-visible { outline: 2px solid #9a8cff; outline-offset: 4px; border-radius: 12px; }
.details-backdrop { z-index: 80; overflow-y: auto; padding: 24px; }
.media-details-modal { position: relative; width: min(900px, 100%); max-height: min(900px, 92vh); overflow-y: auto; margin: auto; border: 1px solid #344253; border-radius: 18px; background: #111b27; box-shadow: 0 24px 90px #000b; }
.details-backdrop-image { display: block; width: 100%; height: 290px; object-fit: cover; background: #182431; }
.details-close { z-index: 2; position: sticky; top: 12px; float: right; margin: 12px 12px -52px 0; background: #101a26dd; }
.details-content { padding: 28px 34px 30px; }
.details-loading { padding: 70px 30px; text-align: center; color: #aab6c5; }
.details-eyebrow { color: #9a8cff; font-size: 11px; font-weight: 700; letter-spacing: .14em; }
.details-content h2 { margin: 8px 0 14px; font-size: clamp(26px, 4vw, 38px); }
.details-content h3 { margin: 25px 0 10px; font-size: 15px; }
.details-meta, .details-genres { display: flex; flex-wrap: wrap; align-items: center; gap: 9px 16px; color: #aab6c5; font-size: 13px; }
.details-rating { color: #f5c96b; font-weight: 700; }
.details-rating small { color: #aab6c5; font-weight: 500; }
.details-genres { margin-top: 15px; }
.details-genres span { padding: 6px 10px; border: 1px solid #344253; border-radius: 20px; color: #d2dbe6; font-size: 11px; }
.details-overview { max-width: 760px; color: #c1ccd8; font-size: 14px; line-height: 1.75; }
.details-cast { display: grid; grid-template-columns: repeat(auto-fill, minmax(105px, 1fr)); gap: 14px; }
.details-cast-person { min-width: 0; display: flex; flex-direction: column; gap: 4px; color: #dbe3ed; font-size: 11px; }
.details-cast-person img, .cast-placeholder { width: 100%; aspect-ratio: 2/3; object-fit: cover; border-radius: 8px; background: #253343; }
.cast-placeholder { display: grid; place-items: center; color: #9a8cff; font-size: 28px; }
.details-cast-person span { color: #8998aa; }
.details-trailer { display: inline-flex; align-items: center; gap: 8px; margin-top: 22px; color: #b6aaff; text-decoration: none; font-weight: 600; }
.details-attribution { margin-top: 28px; color: #748397; font-size: 10px; }
@media(max-width: 650px) {
  .details-backdrop { padding: 10px; }
  .details-backdrop-image { height: 190px; }
  .details-content { padding: 22px 18px; }
}
"""
if "/* TMDB title details */" not in c:
    c2 = c + c2[len(c):] if False else c2
else:
    raise SystemExit("TMDB details CSS marker already exists; no files changed.")

backend.write_text(b2)
frontend.write_text(f2)
styles.write_text(c2)
print("TMDB details and title modal installed.")
print("Next: run Python compile and npm build checks before restarting.")
