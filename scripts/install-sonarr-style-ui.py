from pathlib import Path
p=Path("src/main.jsx")
s=p.read_text()
def once(old,new,label):
 global s
 n=s.count(old)
 if n!=1: raise SystemExit(f"Expected one match for {label}, found {n}")
 s=s.replace(old,new)
once("  const [month, setMonth] = useState('December 2026')\\n  const [calendarMode, setCalendarMode] = useState('Month')", "  const [calendarStart, setCalendarStart] = useState(() => { const d=new Date(); d.setHours(0,0,0,0); return d })\\n  const [selectedTitle, setSelectedTitle] = useState(null)\\n  const [titleDetails, setTitleDetails] = useState(null)\\n  const [titleLoading, setTitleLoading] = useState(false)", "calendar and title state")
old="""    const startDate = new Date(); startDate.setDate(1)
    const endDate = new Date(startDate.getFullYear(), startDate.getMonth()+1, 0)
    const iso = d => d.toISOString().slice(0,10)
    fetch('/api/calendar?start='+iso(startDate)+'&end='+iso(endDate)).then(async r => {
      const data = await r.json()
      if (!r.ok) throw new Error(data.detail || 'Calendar unavailable')
      setReleases(data.map(x => { const d = new Date(x.date); return {...x, day:d.toLocaleDateString('en-GB',{weekday:'short'}).toUpperCase(), date:String(d.getDate()).padStart(2,'0'), time:x.kind==='tv'?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}):'All day', color:x.kind==='tv'?'green':'sand'} }))
    }).catch(() => setReleases([]))
  }, [authState])"""
new="""    const startDate = new Date(calendarStart); startDate.setHours(0,0,0,0)
    const endDate = new Date(startDate); endDate.setDate(endDate.getDate()+6)
    const iso = d => d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')
    fetch('/api/calendar?start='+iso(startDate)+'&end='+iso(endDate)).then(async r => {
      const data = await r.json()
      if (!r.ok) throw new Error(data.detail || 'Calendar unavailable')
      setReleases(data.map(x => { const d = new Date(x.date); return {...x, day:d.toLocaleDateString('en-GB',{weekday:'short'}).toUpperCase(), date:String(d.getDate()).padStart(2,'0'), dateKey:iso(d), time:x.kind==='tv'?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}):'All day', color:x.kind==='tv'?'green':'sand'} }))
    }).catch(() => setReleases([]))
  }, [authState, calendarStart])"""
once(old,new,"seven day calendar data")
once("  const openServiceEditor = (name) => {", """  const openTitleDetails = async (item) => {
    if (!item?.id) { notify('This title does not have a service ID yet'); return }
    const kind = item.type === 'TV' || item.kind === 'tv' ? 'series' : 'movies'
    setSelectedTitle({...item, type:kind==='series'?'TV':'Movie'})
    setTitleDetails(null); setTitleLoading(true)
    try {
      const response = await fetch('/api/library/'+kind+'/'+item.id+'/details')
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not load title details')
      setTitleDetails(data)
    } catch(error) { notify(error.message); setSelectedTitle(null) }
    finally { setTitleLoading(false) }
  }
  const closeTitleDetails = () => { setSelectedTitle(null); setTitleDetails(null); setTitleLoading(false) }
  const openServiceEditor = (name) => {""", "title detail loader")
oldposter="  const Poster = ({ item, small = false }) => <div className={'poster poster-' + item.color + (small ? ' poster-small' : '')}><span className=\"poster-kicker\">{item.type === 'TV' ? 'SERIES' : 'FEATURE FILM'}</span><strong>{item.title}</strong><span className=\"poster-year\">{item.year}</span><div className=\"poster-orb\"/></div>"
newposter="  const Poster = ({ item, small = false }) => <div className={'poster poster-' + item.color + (small ? ' poster-small' : '')}>{item.poster ? <img src={item.poster} alt={item.title+' poster'} loading=\"lazy\"/> : <><span className=\"poster-kicker\">{item.type === 'TV' ? 'SERIES' : 'FEATURE FILM'}</span><strong>{item.title}</strong><span className=\"poster-year\">{item.year}</span><div className=\"poster-orb\"/></>}</div>"
once(oldposter,newposter,"library poster artwork")
oldcard='  const MediaCard = ({ item }) => <div className="media-card"><div className="poster-wrap"><Poster item={item}/><button className="quick-play" onClick={() => notify(\'Playback will be available when Plex or Jellyfin is connected\')}><Play size={17} fill="currentColor"/></button></div><div className="media-info"><div className="media-title">{item.title}</div><div className="media-meta">{item.year} <span>·</span> {item.genre}</div><div className="media-foot"><span className="rating">★ {item.rating}</span><Status>{item.status}</Status></div></div></div>'
newcard='  const MediaCard = ({ item }) => <div className="media-card clickable-media" onClick={()=>openTitleDetails(item)} role="button" tabIndex={0} onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();openTitleDetails(item)}}}><div className="poster-wrap"><Poster item={item}/><button className="quick-play" onClick={e=>{e.stopPropagation();notify("Playback will be available when Plex or Jellyfin is connected")}}><Play size={17} fill="currentColor"/></button></div><div className="media-info"><div className="media-title">{item.title}</div><div className="media-meta">{item.year} <span>·</span> {item.genre}</div><div className="media-foot"><span className="rating">★ {item.rating}</span><Status>{item.status}</Status></div></div></div>'
once(oldcard,newcard,"clickable library card")
start="  const Calendar = () => <>"
end="\n\n  const Downloads = () =>"
a=s.index(start); b=s.index(end,a)
cal="""  const Calendar = () => {
    const days=Array.from({length:7},(_,i)=>{const d=new Date(calendarStart);d.setDate(d.getDate()+i);return d})
    const dateKey=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')
    const shift=n=>setCalendarStart(old=>{const d=new Date(old);d.setDate(d.getDate()+n);return d})
    const range=days[0].toLocaleDateString('en-GB',{day:'numeric',month:'short'})+' – '+days[6].toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'})
    return <div className="calendar-page"><Header title="Release calendar" subtitle="A clear seven-day forecast from Sonarr and Radarr." action={<div className="calendar-nav"><button onClick={()=>shift(-1)} aria-label="Previous day"><ChevronLeft/></button><strong>{range}</strong><button onClick={()=>shift(1)} aria-label="Next day"><ChevronRight/></button><Button onClick={()=>{const d=new Date();d.setHours(0,0,0,0);setCalendarStart(d)}}>Today</Button></div>}/><div className="calendar-legend"><span><i className="dot dot-tv"/> TV episodes</span><span><i className="dot dot-movie"/> Movies</span><span><i className="dot dot-downloaded"/> Downloaded</span></div><div className="sonarr-week">{days.map(d=>{const key=dateKey(d),events=releases.filter(r=>r.dateKey===key);const isToday=key===dateKey(new Date());return <section className={'sonarr-day '+(isToday?'is-today':'')} key={key}><header><span>{d.toLocaleDateString('en-GB',{weekday:'long'}).toUpperCase()}</span><strong>{d.getDate()}</strong><small>{d.toLocaleDateString('en-GB',{month:'short'})}</small></header><div className="sonarr-day-events">{events.map((r,i)=><button className={'sonarr-event '+(r.kind==='tv'?'tv':'movie')+(r.status==='Downloaded'?' downloaded':'')} key={(r.id||r.title)+i} onClick={()=>openTitleDetails({id:r.id,title:r.title,type:r.kind==='tv'?'TV':'Movie',kind:r.kind})}><img src={r.poster||''} alt="" loading="lazy" onError={e=>{e.currentTarget.style.visibility='hidden'}}/><span className="sonarr-event-copy"><b>{r.title}</b><small>{r.detail}</small><small>{r.time}</small></span></button>)}{events.length===0&&<span className="day-empty">No releases</span>}</div></section>})}</div>{releases.length===0&&<div className="empty-state">No releases in this seven-day window. Check your Sonarr and Radarr connections.</div>}</div>
  }"""
s=s[:a]+cal+s[b:]
# insert detail page/modal before service modal
marker="  const serviceModalUI = serviceEditor &&"
if s.count(marker)!=1: raise SystemExit("Could not locate service modal insertion point.")
detail="""  const titleDetailsUI = selectedTitle && <div className="title-detail-overlay"><div className="title-detail-page"><button className="title-back" onClick={closeTitleDetails}><ArrowLeft size={17}/> Back to {page==='Calendar'?'calendar':'library'}</button>{titleLoading?<div className="empty-state">Loading title information from {selectedTitle.type==='TV'?'Sonarr':'Radarr'}…</div>:titleDetails&&<><section className="title-hero" style={titleDetails.backdrop?{backgroundImage:'linear-gradient(90deg,#090e18f2 0%,#090e18c9 52%,#090e1840 100%),url('+JSON.stringify(titleDetails.backdrop)+')'}:{}}><img className="title-poster" src={titleDetails.poster||''} alt={titleDetails.title} onError={e=>{e.currentTarget.style.visibility='hidden'}}/><div className="title-hero-copy"><div className="eyebrow">{titleDetails.kind==='tv'?'TV SERIES':'MOVIE'} / {titleDetails.year||''}</div><h1>{titleDetails.title}</h1><div className="title-badges"><span>{titleDetails.status||'In library'}</span>{titleDetails.rating!=null&&<span>★ {titleDetails.rating}</span>}{titleDetails.network&&<span>{titleDetails.network}</span>}{titleDetails.runtime&&<span>{titleDetails.runtime} min</span>}</div><p>{titleDetails.overview||'No synopsis is available from your media manager.'}</p><div className="title-genres">{(titleDetails.genres||[]).map(g=><span key={g}>{g}</span>)}</div></div></section>{titleDetails.kind==='tv'?<><div className="detail-stats"><div><b>{titleDetails.seasonCount||0}</b><span>SEASONS</span></div><div><b>{titleDetails.episodeCount||0}</b><span>EPISODES</span></div><div><b>{titleDetails.episodeFileCount||0}</b><span>DOWNLOADED</span></div></div><section className="detail-section"><h2>Seasons & episodes</h2>{(titleDetails.seasons||[]).filter(x=>x.seasonNumber>0).map(season=>{const eps=(titleDetails.episodes||[]).filter(e=>e.season===season.seasonNumber);return <div className="season-block" key={season.seasonNumber}><h3>Season {season.seasonNumber}<span>{eps.filter(e=>e.hasFile).length} / {eps.length} downloaded</span></h3><div className="episode-table"><div className="episode-head"><span>EPISODE</span><span>TITLE</span><span>AIR DATE</span><span>STATUS</span></div>{eps.map(ep=><div className="episode-row" key={ep.id}><b>{String(ep.number).padStart(2,'0')}</b><div><strong>{ep.title}</strong>{ep.overview&&<small>{ep.overview}</small>}</div><span>{ep.airDate?new Date(ep.airDate).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):'TBA'}</span><em className={ep.hasFile?'is-downloaded':'is-missing'}>{ep.hasFile?'Downloaded':ep.airDate&&new Date(ep.airDate)>new Date()?'Upcoming':'Missing'}</em></div>)}</div></div>})}</section></>:<div className="detail-stats"><div><b>{titleDetails.status==='Downloaded'?'Yes':'No'}</b><span>IN LIBRARY</span></div><div><b>{titleDetails.runtime||'—'}</b><span>MINUTES</span></div><div><b>{titleDetails.releaseDate?new Date(titleDetails.releaseDate).toLocaleDateString('en-GB'):'—'}</b><span>RELEASE DATE</span></div></div>}<section className="detail-section"><h2>Download & import history</h2>{(titleDetails.history||[]).length?<div className="history-table">{titleDetails.history.map((h,i)=><div className="history-row" key={i}><span>{h.date?new Date(h.date).toLocaleString('en-GB'):'—'}</span><b>{h.eventType}</b><span>{h.sourceTitle||((h.season!=null)?'S'+String(h.season).padStart(2,'0')+'E'+String(h.number).padStart(2,'0')+' · '+h.episodeTitle:'')}</span></div>)}</div>:<p className="detail-muted">No history records were returned by the media manager.</p>}</section></>}</div></div>;
"""
s=s.replace(marker,detail+marker)
once("return <div className=\"app-shell\">", "return <div className=\"app-shell\">", "app shell marker")
once("{serviceModalUI}{toast&&", "{titleDetailsUI}{serviceModalUI}{toast&&", "render title detail page")
p.write_text(s)
print("Seven-day Sonarr-style calendar and clickable Sonarr/Radarr detail pages installed.")
