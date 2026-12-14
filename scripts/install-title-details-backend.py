from pathlib import Path

p=Path("backend/main.py")
s=p.read_text()
marker='@app.get("/api/downloads")'
if s.count(marker)!=1: raise SystemExit("Could not locate live downloads route exactly once.")
routes = '''
@app.get("/api/library/series/{series_id}/details")
async def series_details(series_id: int, session=Depends(require_session)):
    async with httpx.AsyncClient(timeout=15, follow_redirects=True, trust_env=False) as client:
        series = await _arr_get(client, "sonarr", f"/api/v3/series/{series_id}")
        episodes = await _arr_get(client, "sonarr", "/api/v3/episode", {"seriesId": series_id})
        try:
            history = await _arr_get(client, "sonarr", "/api/v3/history", {
                "seriesId": series_id, "page": 1, "pageSize": 250,
                "sortKey": "date", "sortDirection": "descending",
                "includeSeries": "true", "includeEpisode": "true"
            })
            history = history.get("records", []) if isinstance(history, dict) else history
        except HTTPException:
            history = []
    images = series.get("images", [])
    poster = next((i.get("remoteUrl") for i in images if i.get("coverType") == "poster"), None)
    backdrop = next((i.get("remoteUrl") for i in images if i.get("coverType") == "fanart"), None)
    episode_rows = []
    for ep in episodes:
        episode_rows.append({
            "id": ep.get("id"), "season": ep.get("seasonNumber", 0),
            "number": ep.get("episodeNumber", 0), "title": ep.get("title", "TBA"),
            "overview": ep.get("overview", ""), "airDate": ep.get("airDateUtc") or ep.get("airDate"),
            "hasFile": bool(ep.get("hasFile")), "monitored": bool(ep.get("monitored")),
            "file": ep.get("episodeFile", {}).get("relativePath") if isinstance(ep.get("episodeFile"), dict) else None
        })
    history_rows = []
    for item in history:
        ep = item.get("episode") or {}
        history_rows.append({
            "date": item.get("date"), "eventType": item.get("eventType", ""),
            "sourceTitle": item.get("sourceTitle", ""),
            "season": ep.get("seasonNumber"), "number": ep.get("episodeNumber"),
            "episodeTitle": ep.get("title", "")
        })
    return {
        "kind": "tv", "id": series_id, "title": series.get("title", "Untitled"),
        "year": series.get("year"), "overview": series.get("overview", ""),
        "status": series.get("status", ""), "network": series.get("network", ""),
        "runtime": series.get("runtime"), "genres": series.get("genres", []),
        "rating": (series.get("ratings") or {}).get("value"),
        "poster": poster, "backdrop": backdrop,
        "seasonCount": series.get("statistics", {}).get("seasonCount", 0),
        "episodeFileCount": series.get("statistics", {}).get("episodeFileCount", 0),
        "episodeCount": series.get("statistics", {}).get("episodeCount", len(episodes)),
        "seasons": series.get("seasons", []),
        "episodes": sorted(episode_rows, key=lambda e: (e["season"], e["number"])),
        "history": history_rows
    }

@app.get("/api/library/movies/{movie_id}/details")
async def movie_details(movie_id: int, session=Depends(require_session)):
    async with httpx.AsyncClient(timeout=15, follow_redirects=True, trust_env=False) as client:
        movie = await _arr_get(client, "radarr", f"/api/v3/movie/{movie_id}")
        try:
            history = await _arr_get(client, "radarr", "/api/v3/history", {
                "movieId": movie_id, "page": 1, "pageSize": 100,
                "sortKey": "date", "sortDirection": "descending",
                "includeMovie": "true"
            })
            history = history.get("records", []) if isinstance(history, dict) else history
        except HTTPException:
            history = []
    images = movie.get("images", [])
    poster = next((i.get("remoteUrl") for i in images if i.get("coverType") == "poster"), None)
    backdrop = next((i.get("remoteUrl") for i in images if i.get("coverType") == "fanart"), None)
    return {
        "kind": "movie", "id": movie_id, "title": movie.get("title", "Untitled"),
        "year": movie.get("year"), "overview": movie.get("overview", ""),
        "status": "Downloaded" if movie.get("hasFile") else ("Monitored" if movie.get("monitored") else "Unmonitored"),
        "runtime": movie.get("runtime"), "genres": movie.get("genres", []),
        "rating": (movie.get("ratings") or {}).get("value"),
        "poster": poster, "backdrop": backdrop,
        "studio": movie.get("studio"), "releaseDate": movie.get("digitalRelease") or movie.get("physicalRelease") or movie.get("inCinemas"),
        "history": [{"date": h.get("date"), "eventType": h.get("eventType", ""), "sourceTitle": h.get("sourceTitle", "")} for h in history]
    }

'''
s=s.replace(marker,routes+marker)
old='''        items.append({"title": series.get("title", "TV episode"), "date": x.get("airDateUtc") or x.get("airDate"),
                      "detail": f"S{x.get('seasonNumber', 0):02}E{x.get('episodeNumber', 0):02} · {x.get('title', '')}",
                      "kind": "tv", "status": x.get("hasFile") and "Downloaded" or "Upcoming"})'''
new='''        series_images = series.get("images", [])
        items.append({"title": series.get("title", "TV episode"), "date": x.get("airDateUtc") or x.get("airDate"),
                      "detail": f"S{x.get('seasonNumber', 0):02}E{x.get('episodeNumber', 0):02} · {x.get('title', '')}",
                      "kind": "tv", "id": series.get("id"), "episodeId": x.get("id"),
                      "poster": next((i.get("remoteUrl") for i in series_images if i.get("coverType") == "poster"), None),
                      "status": x.get("hasFile") and "Downloaded" or "Upcoming"})'''
if s.count(old)!=1: raise SystemExit("Could not find TV calendar event mapping.")
s=s.replace(old,new)
old='''        items.append({"title": x.get("title", "Movie"), "date": x.get("digitalRelease") or x.get("physicalRelease") or x.get("inCinemas"),
                      "detail": "Movie release", "kind": "movie", "status": "Downloaded" if x.get("hasFile") else "Upcoming"})'''
new='''        movie_images = x.get("images", [])
        items.append({"title": x.get("title", "Movie"), "date": x.get("digitalRelease") or x.get("physicalRelease") or x.get("inCinemas"),
                      "detail": "Movie release", "kind": "movie", "id": x.get("id"),
                      "poster": next((i.get("remoteUrl") for i in movie_images if i.get("coverType") == "poster"), None),
                      "status": "Downloaded" if x.get("hasFile") else "Upcoming"})'''
if s.count(old)!=1: raise SystemExit("Could not find movie calendar event mapping.")
s=s.replace(old,new)
p.write_text(s)
print("Sonarr/Radarr detail and history API routes installed.")
