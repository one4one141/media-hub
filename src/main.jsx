import React, { useEffect, useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Activity, ArrowDownToLine, ArrowLeft, ArrowRight, Bell, CalendarDays,
  Check, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, Clapperboard,
  Clock3, CloudDownload, Compass, Download, Film, FolderOpen, Gauge,
  HardDrive, Home, LayoutDashboard, ListFilter, Menu, MoreHorizontal,
  Play, Plus, Search, Settings, ShieldCheck, SlidersHorizontal, Sparkles,
  Tv, Wifi, X, Zap
} from 'lucide-react'
import './style.css'

const navGroups = [
  { label: 'OVERVIEW', items: [{ id: 'Dashboard', icon: LayoutDashboard }, { id: 'Calendar', icon: CalendarDays }, { id: 'Activity', icon: Activity }] },
  { label: 'YOUR LIBRARY', items: [{ id: 'Discover', icon: Compass }, { id: 'Movies', icon: Film }, { id: 'TV Shows', icon: Tv }] },
  { label: 'MANAGE', items: [{ id: 'Requests', icon: Clapperboard }, { id: 'Downloads', icon: CloudDownload }] },
]
const calendarDays = Array.from({ length: 35 }, (_, i) => i - 2)

function formatBytes(bytes=0) { const n=Number(bytes)||0; if(n<1024) return n+' B'; const units=['KB','MB','GB','TB']; let v=n/1024, i=0; while(v>=1024&&i<units.length-1){v/=1024;i++} return v.toFixed(1)+' '+units[i] }

function App() {
  const [page, setPage] = useState('Dashboard')
  const [movies, setMovies] = useState([])
  const [shows, setShows] = useState([])
  const [releases, setReleases] = useState([])
  const [downloads, setDownloads] = useState([])
  const [liveSummary, setLiveSummary] = useState({movies:null,series:null,downloads:null,errors:{}})
  const [liveErrors, setLiveErrors] = useState({})
  const [search, setSearch] = useState('')
  const [query, setQuery] = useState('')
  const [month, setMonth] = useState('December 2026')
  const [calendarMode, setCalendarMode] = useState('Month')
  const [filter, setFilter] = useState('All')
  const [toast, setToast] = useState('')
  const [mobileNav, setMobileNav] = useState(false)
  const [connections, setConnections] = useState({ Sonarr: false, Radarr: false, qBittorrent: false, Seerr: false, Plex: false, Jellyfin: false })
  const [showAdd, setShowAdd] = useState(false)
  const [settingsTab, setSettingsTab] = useState('Services')
  const [authState, setAuthState] = useState('checking')
  const [csrfToken, setCsrfToken] = useState('')
  const [loginPassword, setLoginPassword] = useState('')
  const [loginError, setLoginError] = useState('')
  const [serviceConfigs, setServiceConfigs] = useState({})
  const [serviceEditor, setServiceEditor] = useState('')
  const [serviceForm, setServiceForm] = useState({url:'',api_key:'',username:'',password:'',token:''})
  const [serviceSaving, setServiceSaving] = useState(false)
  const [serviceTesting, setServiceTesting] = useState(false)
  useEffect(() => {
    fetch('/api/auth/status').then(r => r.json()).then(async status => {
      if (!status.password_configured) { setAuthState('setup'); return }
      const me = await fetch('/api/auth/me')
      if (me.ok) { const data = await me.json(); setCsrfToken(data.csrf_token || '') }
      setAuthState(me.ok ? 'authenticated' : 'login')
    }).catch(() => setAuthState('offline'))
  }, [])
  useEffect(() => {
    if (authState !== 'authenticated' || settingsTab !== 'Services') return
    fetch('/api/settings/services').then(r => { if (!r.ok) throw new Error(); return r.json() })
      .then(setServiceConfigs).catch(() => notify('Could not load saved service settings'))
  }, [authState, settingsTab])
  useEffect(() => {
    if (authState !== 'authenticated') return
    const headers = {}
    const load = async (path) => {
      const response = await fetch(path, {headers})
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Service request failed')
      return data
    }
    const run = async () => {
      const errors = {}
      const [movieResult, showResult, downloadResult, summaryResult] = await Promise.allSettled([
        load('/api/library/movies'), load('/api/library/series'), load('/api/downloads'), load('/api/dashboard/summary')
      ])
      if (movieResult.status === 'fulfilled') setMovies(movieResult.value.map(x => ({...x, genre:'', rating:'—', color:'sand', type:'Movie'})))
      else { setMovies([]); errors.radarr = movieResult.reason.message }
      if (showResult.status === 'fulfilled') setShows(showResult.value.map(x => ({...x, genre:'', rating:'—', color:'green', type:'TV'})))
      else { setShows([]); errors.sonarr = showResult.reason.message }
      if (downloadResult.status === 'fulfilled') setDownloads(downloadResult.value.items.map(x => ({
        name:x.name, meta:x.state, progress:x.progress, speed: x.dlspeed ? (x.dlspeed/1048576).toFixed(1)+' MB/s' : x.state,
        size: formatBytes(x.downloaded)+' / '+formatBytes(x.size), state: x.progress >= 100 ? 'Completed' : 'Downloading', hash:x.hash
      })))
      else { setDownloads([]); errors.qbittorrent = downloadResult.reason.message }
      if (summaryResult.status === 'fulfilled') setLiveSummary(summaryResult.value)
      setLiveErrors(errors)
    }
    run()
  }, [authState])
  useEffect(() => {
    if (authState !== 'authenticated') return
    const startDate = new Date(); startDate.setDate(1)
    const endDate = new Date(startDate.getFullYear(), startDate.getMonth()+1, 0)
    const iso = d => d.toISOString().slice(0,10)
    fetch('/api/calendar?start='+iso(startDate)+'&end='+iso(endDate)).then(async r => {
      const data = await r.json()
      if (!r.ok) throw new Error(data.detail || 'Calendar unavailable')
      setReleases(data.map(x => { const d = new Date(x.date); return {...x, day:d.toLocaleDateString('en-GB',{weekday:'short'}).toUpperCase(), date:String(d.getDate()).padStart(2,'0'), time:x.kind==='tv'?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}):'All day', color:x.kind==='tv'?'green':'sand'} }))
    }).catch(() => setReleases([]))
  }, [authState])
  const signIn = async (event) => {
    event.preventDefault(); setLoginError('')
    try {
      const response = await fetch('/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({password:loginPassword})})
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Sign-in failed')
      setCsrfToken(data.csrf_token); setLoginPassword(''); setAuthState('authenticated')
    } catch(error) { setLoginError(error.message) }
  }
  const openServiceEditor = (name) => {
    const saved = serviceConfigs[name.toLowerCase()] || {}
    setServiceForm({url:saved.url || '',api_key:'',username:saved.username || '',password:'',token:''})
    setServiceEditor(name)
  }
  const testService = async () => {
    setServiceTesting(true)
    try {
      const response = await fetch('/api/settings/services/' + serviceEditor.toLowerCase() + '/test',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrfToken},body:JSON.stringify(serviceForm)})
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Connection test failed')
      notify(data.message || 'Connection successful')
    } catch(error) { notify(error.message) } finally { setServiceTesting(false) }
  }
  const saveService = async (event) => {
    event.preventDefault(); setServiceSaving(true)
    try {
      const response = await fetch('/api/settings/services/' + serviceEditor.toLowerCase(),{method:'PUT',headers:{'Content-Type':'application/json','X-CSRF-Token':csrfToken},body:JSON.stringify(serviceForm)})
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not save settings')
      setServiceConfigs(old=>({...old,[serviceEditor.toLowerCase()]:data})); setServiceEditor('')
      notify(serviceEditor + ' settings saved')
    } catch(error) { notify(error.message) } finally { setServiceSaving(false) }
  }
  const signOut = async () => {
    try { await fetch('/api/auth/logout',{method:'POST',headers:{'X-CSRF-Token':csrfToken}}) } catch {}
    setCsrfToken(''); setAuthState('login'); go('Dashboard')
  }

  const notify = (message) => { setToast(message); window.setTimeout(() => setToast(''), 2600) }
  const allMedia = [...movies, ...shows]
  const filteredMedia = useMemo(() => allMedia.filter(item => item.title.toLowerCase().includes(search.toLowerCase()) && (filter === 'All' || item.type === filter)), [search, filter])
  const go = (target) => { setPage(target); setMobileNav(false); setSearch(''); setFilter('All') }

  const Header = ({ title, subtitle, action }) => (
    <div className="page-heading">
      <div><div className="eyebrow">MEDIAHUB / {title.toUpperCase()}</div><h1>{title}</h1><p>{subtitle}</p></div>
      {action && <div className="heading-action">{action}</div>}
    </div>
  )
  const Button = ({ children, variant = 'secondary', onClick, icon: Icon }) => <button className={'btn ' + variant} onClick={onClick}>{Icon && <Icon size={16}/>} {children}</button>
  const Status = ({ children }) => <span className={'status ' + children.toLowerCase().replaceAll(' ', '-')}>{children}</span>
  const Poster = ({ item, small = false }) => <div className={'poster poster-' + item.color + (small ? ' poster-small' : '')}><span className="poster-kicker">{item.type === 'TV' ? 'SERIES' : 'FEATURE FILM'}</span><strong>{item.title}</strong><span className="poster-year">{item.year}</span><div className="poster-orb"/></div>
  const MediaCard = ({ item }) => <div className="media-card"><div className="poster-wrap"><Poster item={item}/><button className="quick-play" onClick={() => notify('Playback will be available when Plex or Jellyfin is connected')}><Play size={17} fill="currentColor"/></button></div><div className="media-info"><div className="media-title">{item.title}</div><div className="media-meta">{item.year} <span>·</span> {item.genre}</div><div className="media-foot"><span className="rating">★ {item.rating}</span><Status>{item.status}</Status></div></div></div>

  const Dashboard = () => (
    <>
      <Header title="Dashboard" subtitle="Your media universe, all in one place." action={<Button variant="primary" icon={Plus} onClick={() => go('Discover')}>Discover media</Button>}/>
      <section className="welcome-panel"><div className="welcome-copy"><div className="welcome-tag"><Sparkles size={13}/> YOUR MEDIA, CONNECTED</div><h2>Everything you love.<br/><em>One place to find it.</em></h2><p>Keep track of your movies, shows, upcoming releases and downloads from one simple hub.</p><Button variant="light" onClick={() => go('Settings')}>Connect your services <ArrowRight size={15}/></Button></div><div className="welcome-art"><div className="art-ring ring-one"/><div className="art-ring ring-two"/><div className="art-screen"><Clapperboard size={48}/><span>MEDIAHUB</span></div><div className="art-float float-a"><Film size={18}/></div><div className="art-float float-b"><Tv size={18}/></div><div className="art-float float-c"><Play size={16} fill="currentColor"/></div></div></section>
      <div className="stats-grid">
        {[{label:'MOVIES',value:liveSummary.movies ?? '—',note:'In your library',icon:Film},{label:'TV SHOWS',value:liveSummary.series ?? '—',note:'In your library',icon:Tv},{label:'DOWNLOADING',value:liveSummary.downloads?.active ?? '—',note:liveSummary.downloads?.error || 'Active transfers',icon:Download},{label:'UPCOMING',value:releases.length,note:'Calendar releases',icon:CalendarDays}].map(s=><div className="stat-card" key={s.label}><div className="stat-top"><span>{s.label}</span><s.icon size={17}/></div><div className="stat-value">{s.value}</div><div className="stat-note">{s.note}</div></div>)}
      </div>
      <section className="section-block"><div className="section-title"><div><h2>Coming up</h2><p>Upcoming releases to look forward to</p></div><button className="text-link" onClick={() => go('Calendar')}>Full calendar <ArrowRight size={14}/></button></div><div className="release-strip">{releases.slice(0,3).map(r=><div className="release-card" key={r.title}><div className="release-date"><span>{r.day}</span><strong>{r.date}</strong></div><div className={'release-icon ' + r.color}>{r.kind === 'tv' ? <Tv/> : <Film/>}</div><div className="release-copy"><strong>{r.title}</strong><span>{r.detail}</span></div><span className="release-time">{r.time}</span></div>)}</div></section>
      <section className="section-block"><div className="section-title"><div><h2>Recently added</h2><p>Pick up where you left off</p></div><button className="text-link" onClick={() => go('Movies')}>View library <ArrowRight size={14}/></button></div><div className="media-grid">{[movies[0],shows[0],movies[2],shows[1]].map(item=><MediaCard key={item.title} item={item}/>)}</div></section>
    </>
  )

  const Library = ({ tv = false }) => {
    const items = tv ? shows : movies
    return <><Header title={tv ? 'TV Shows' : 'Movies'} subtitle={tv ? 'All your series, seasons and episodes.' : 'Your movie collection, organised.'} action={<Button icon={Plus} variant="primary" onClick={() => go('Discover')}>Add {tv ? 'show' : 'movie'}</Button>}/><div className="toolbar"><div className="searchbox"><Search size={16}/><input value={search} onChange={e=>setSearch(e.target.value)} placeholder={'Search ' + (tv ? 'TV shows' : 'movies') + '...'}/></div><button className={'filter-chip ' + (filter === 'All' ? 'selected' : '')} onClick={()=>setFilter('All')}>All</button><button className={'filter-chip ' + (filter === (tv ? 'TV' : 'Movie') ? 'selected' : '')} onClick={()=>setFilter(tv ? 'TV' : 'Movie')}>{tv ? 'TV Shows' : 'Movies'}</button><button className="filter-chip" onClick={()=>notify('More library filters will be available with the live services')}><SlidersHorizontal size={14}/> Filters</button></div>{liveErrors[tv?'sonarr':'radarr'] && <div className="info-note">{liveErrors[tv?'sonarr':'radarr']}</div>}<div className="media-grid library-grid">{(search ? filteredMedia.filter(x=>x.type===(tv?'TV':'Movie')) : items).map(item=><MediaCard key={item.title} item={item}/>)}{(search ? filteredMedia.filter(x=>x.type===(tv?'TV':'Movie')) : items).length===0 && <div className="empty-state">No titles match your search.</div>}</div></>
  }

  const Calendar = () => <><Header title="Release calendar" subtitle="Never miss a premiere, episode or movie release." action={<div className="segmented"><button className={calendarMode==='Month'?'active':''} onClick={()=>setCalendarMode('Month')}>Month</button><button className={calendarMode==='Week'?'active':''} onClick={()=>setCalendarMode('Week')}>Week</button><button className={calendarMode==='List'?'active':''} onClick={()=>setCalendarMode('List')}>List</button></div>}/><div className="calendar-toolbar"><div className="month-control"><button onClick={()=>setMonth('November 2026')}><ChevronLeft size={18}/></button><strong>{month}</strong><button onClick={()=>setMonth('January 2027')}><ChevronRight size={18}/></button></div><Button onClick={()=>setMonth('December 2026')}>Today</Button><div className="calendar-legend"><span><i className="dot dot-tv"/> TV</span><span><i className="dot dot-movie"/> Movies</span></div></div>{calendarMode==='List' ? <div className="upcoming-list">{releases.map(r=><div className="upcoming-row" key={r.title}><div className="upcoming-day"><b>{r.date}</b><span>{r.day}</span></div><div className={'release-icon '+r.color}>{r.kind==='tv'?<Tv/>:<Film/>}</div><div className="release-copy"><strong>{r.title}</strong><span>{r.detail}</span></div><span className="release-time">{r.time}</span></div>)}</div> : <div className="calendar-grid"><div className="calendar-weekdays">{['MON','TUE','WED','THU','FRI','SAT','SUN'].map(d=><span key={d}>{d}</span>)}</div>{calendarDays.map((d,i)=><div className={'calendar-cell '+(d<1||d>31?'muted':'')+(d===14?' today':'')} key={i}><span className="cell-date">{d<1?30+d:d>31?d-31:d}</span>{d===15&&<div className="calendar-event tv-event">The Last of Us</div>}{d===16&&<div className="calendar-event movie-event">The Batman</div>}{d===17&&<div className="calendar-event tv-event">Severance</div>}{d===19&&<div className="calendar-event movie-event">Dune: Messiah</div>}</div>)}</div>}</>

  const Downloads = () => <><Header title="Downloads" subtitle="Monitor and manage everything moving through your download queue." action={<Button icon={Plus} variant="primary" onClick={()=>setShowAdd(true)}>Add download</Button>}/><div className="download-summary"><div><span>ACTIVE DOWNLOADS</span><strong>{downloads.filter(d=>d.state==='Downloading').length}</strong></div><div><span>COMPLETED</span><strong>{downloads.filter(d=>d.state==='Completed').length}</strong></div><div><span>DOWNLOAD SPEED</span><strong>{liveSummary.downloads?.speed != null ? (liveSummary.downloads.speed/1048576).toFixed(1)+' MB/s' : '—'}</strong></div><div><span>QUEUE TOTAL</span><strong>{downloads.length}</strong></div></div><div className="section-title"><div><h2>Transfer queue</h2><p>2 active · 1 completed</p></div><button className="text-link" onClick={()=>notify('Queue refreshed (demo)')}><Activity size={14}/> Refresh</button></div><div className="download-list">{downloads.map(d=><div className="download-row" key={d.name}><div className="download-file"><div className="file-icon"><Film size={19}/></div><div><strong>{d.name}</strong><span>{d.meta}</span></div></div><div className="download-progress"><div className="progress-track"><i style={{width:d.progress+'%'}}/></div><div className="progress-meta"><span>{d.progress}% · {d.size}</span><span>{d.speed}</span></div></div><Status>{d.state}</Status><button className="icon-button" onClick={()=>notify(d.state==='Completed'?'Download details opened':'Download controls will connect to qBittorrent')}><MoreHorizontal size={19}/></button></div>)}</div><div className="info-note"><ShieldCheck size={17}/><span>Downloads will be managed through your own qBittorrent instance. Connect it in Settings to enable live controls.</span></div>{showAdd&&<div className="modal-backdrop" onClick={()=>setShowAdd(false)}><div className="modal" onClick={e=>e.stopPropagation()}><button className="modal-close" onClick={()=>setShowAdd(false)}><X/></button><div className="modal-icon"><ArrowDownToLine/></div><h2>Add a download</h2><p>Paste a magnet link or torrent URL to send it to your downloader.</p><input className="modal-input" placeholder="magnet:?xt=urn:btih:..."/><Button variant="primary" onClick={()=>{setShowAdd(false);notify('Connect qBittorrent in Settings to add downloads')}}>Add to queue</Button></div></div>}</>

  const Requests = () => <><Header title="Requests" subtitle="Keep track of the movies and shows you want to watch." action={<Button icon={Plus} variant="primary" onClick={()=>go('Discover')}>New request</Button>}/><div className="request-banner"><div className="request-symbol"><Clapperboard size={27}/></div><div><h2>Your next favourite, one request away.</h2><p>Search for a movie or show and add it to your request list.</p></div><Button variant="light" onClick={()=>go('Discover')}>Explore titles <ArrowRight size={15}/></Button></div><div className="empty-state large"><div className="empty-icon"><FolderOpen size={27}/></div><h3>Requests will appear here</h3><p>Connect Seerr in Settings to sync your requests and approval status.</p></div></>

  const Discover = () => <><Header title="Discover" subtitle="Find something brilliant to watch next."/><div className="discover-hero"><div><span className="welcome-tag"><Sparkles size={13}/> FIND YOUR NEXT WATCH</span><h2>What are you<br/>in the mood for?</h2><p>Search your connected media services for films and series.</p></div><div className="discover-decoration"><Film size={65}/><Sparkles size={26}/></div></div><div className="searchbox discover-search"><Search size={18}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search movies, TV shows, people..."/><button onClick={()=>notify(query?'Connect Sonarr, Radarr or Seerr to search for '+query:'Enter a title to search')}>Search</button></div><div className="section-title"><div><h2>Popular picks</h2><p>A few ideas to get you started</p></div></div><div className="media-grid">{[movies[0],shows[1],movies[4],shows[3]].map(item=><MediaCard key={item.title} item={item}/>)}</div></>

  const ActivityPage = () => <><Header title="Activity" subtitle="A timeline of what's happening across your media setup."/><div className="activity-list">{[{icon:Check,title:'Civil War (2024) completed',detail:'Download finished · Today, 14:32',color:'green'},{icon:Download,title:'Planet Earth III started downloading',detail:'Sonarr · Today, 13:18',color:'blue'},{icon:Plus,title:'The Creator added to wanted list',detail:'Radarr · Yesterday, 19:46',color:'purple'},{icon:Tv,title:'Severance S02E09 imported',detail:'Sonarr · Yesterday, 18:20',color:'orange'}].map((a,i)=><div className="activity-row" key={i}><div className={'activity-icon '+a.color}><a.icon size={17}/></div><div><strong>{a.title}</strong><span>{a.detail}</span></div><ChevronRight size={17}/></div>)}</div><div className="info-note"><Activity size={17}/><span>Live activity will appear here when your services are connected.</span></div></>

  const SettingsPage = () => <><Header title="Settings" subtitle="Connect your services and make MediaHub yours."/><div className="settings-layout"><div className="settings-tabs">{['Services','General','Appearance','About'].map(t=><button className={settingsTab===t?'active':''} onClick={()=>setSettingsTab(t)} key={t}>{t==='Services'?<Wifi size={16}/>:t==='General'?<SlidersHorizontal size={16}/>:t==='Appearance'?<Sparkles size={16}/>:<CircleHelp size={16}/>} {t}</button>)}</div><div className="settings-content">{settingsTab==='Services'?<><div className="settings-intro"><h2>Connected services</h2><p>Change server addresses and credentials at any time. Secrets are encrypted and stored on Ubuntu; saved keys are never sent back to this page.</p></div>{[{name:'Sonarr',desc:'TV series management and episode calendar',icon:Tv,tag:'TV & Episodes'},{name:'Radarr',desc:'Movie library, releases and movie calendar',icon:Film,tag:'Movies'},{name:'qBittorrent',desc:'Download queue, progress and transfer controls',icon:CloudDownload,tag:'Downloader'},{name:'Seerr',desc:'Discover and manage movie and TV requests',icon:Clapperboard,tag:'Requests'},{name:'Plex',desc:'Media playback and server library (coming soon)',icon:Play,tag:'Coming soon',soon:true},{name:'Jellyfin',desc:'Open-source media playback (coming soon)',icon:Play,tag:'Coming soon',soon:true}].map(s=><div className="service-card" key={s.name}><div className="service-icon"><s.icon size={20}/></div><div className="service-copy"><strong>{s.name}</strong><span>{s.desc}</span></div><span className="service-tag">{s.tag}</span><div className="service-action">{serviceConfigs[s.name.toLowerCase()]?.configured?<span className="connected"><i/> Details saved</span>:<span className="service-tag">Not configured</span>}<Button onClick={()=>openServiceEditor(s.name)}>{serviceConfigs[s.name.toLowerCase()]?.configured?"Edit":"Configure"}</Button></div></div>)}</>:settingsTab==='General'?<div className="settings-intro"><h2>General preferences</h2><p>Timezone, date format and default calendar preferences will be configurable here.</p><div className="preference-row"><div><strong>Calendar starts on</strong><span>Choose your preferred first day of the week.</span></div><select defaultValue="Monday"><option>Monday</option><option>Sunday</option></select></div></div>:settingsTab==='Appearance'?<div className="settings-intro"><h2>Appearance</h2><p>MediaHub currently uses its dark theme. Theme customisation will be added here.</p></div>:<div className="settings-intro"><h2>MediaHub</h2><p>Version 1.0.0 · Your personal media universe.</p><p>Built to bring your existing media services together in one place.</p></div>}</div></div></>

  if (authState !== 'authenticated') return <div className="auth-screen"><div className="auth-card"><div className="brand-mark"><Clapperboard size={22}/></div><div className="eyebrow">YOUR MEDIA, ONE PLACE</div><h1>{authState==='setup'?'Finish first-run setup':'Welcome to MediaHub'}</h1><p>Sign in to manage your personal media hub.</p>{authState==='checking'?<p>Checking MediaHub…</p>:authState==='offline'?<p className="auth-error">MediaHub backend is not reachable. Open this page from Ubuntu once the server is running.</p>:authState==='setup'?<div className="auth-help">On Ubuntu, run <code>python -m backend.setup_admin</code> from the MediaHub project folder, then refresh.</div>:<form onSubmit={signIn}><label>MediaHub password</label><input type="password" autoComplete="current-password" value={loginPassword} onChange={e=>setLoginPassword(e.target.value)} placeholder="Enter your password" required/><button className="btn primary" type="submit">Sign in <ArrowRight size={15}/></button>{loginError&&<p className="auth-error">{loginError}</p>}</form>}</div></div>;

  const serviceModalUI = serviceEditor && <div className="modal-backdrop" onClick={()=>setServiceEditor('')}><form className="modal service-modal" onSubmit={saveService} onClick={e=>e.stopPropagation()}><button type="button" className="modal-close" onClick={()=>setServiceEditor('')}><X/></button><div className="modal-icon"><Settings/></div><h2>{serviceEditor} settings</h2><p>Enter the local address and credentials. Leave a saved secret blank to keep the existing value.</p><label>Server URL</label><input className="modal-input" type="url" placeholder="http://192.168.0.x:port" value={serviceForm.url} onChange={e=>setServiceForm(v=>({...v,url:e.target.value}))}/>{serviceEditor==='qBittorrent'?<><label>Username</label><input className="modal-input" value={serviceForm.username} onChange={e=>setServiceForm(v=>({...v,username:e.target.value}))} placeholder="qBittorrent username"/><label>Password</label><input className="modal-input" type="password" value={serviceForm.password} onChange={e=>setServiceForm(v=>({...v,password:e.target.value}))} placeholder="Blank keeps saved password"/></>:<><label>{serviceEditor==='Plex'?'Token':'API key'}</label><input className="modal-input" type="password" value={serviceEditor==='Plex'?serviceForm.token:serviceForm.api_key} onChange={e=>setServiceForm(v=>({...v,[serviceEditor==='Plex'?'token':'api_key']:e.target.value}))} placeholder="Blank keeps saved credential"/></>}<div className="service-form-actions"><button type="button" className="btn" onClick={testService} disabled={serviceTesting}>{serviceTesting?'Testing…':'Test connection'}</button><button type="button" className="btn" onClick={()=>setServiceEditor('')}>Cancel</button><button className="btn primary" type="submit" disabled={serviceSaving}>{serviceSaving?'Saving…':'Save settings'}</button></div></form></div>;

  const pages = { Dashboard: <Dashboard/>, Calendar: <Calendar/>, Activity: <ActivityPage/>, Discover: <Discover/>, Movies: <Library/>, 'TV Shows': <Library tv/>, Requests: <Requests/>, Downloads: <Downloads/>, Settings: <SettingsPage/> }

  return <div className="app-shell"><aside className={'sidebar '+(mobileNav?'mobile-open':'')}><div className="brand"><div className="brand-mark"><Clapperboard size={20}/></div><span>media<span className="brand-accent">hub</span></span><button className="close-nav" onClick={()=>setMobileNav(false)}><X size={19}/></button></div><div className="profile-card"><div className="profile-avatar">M</div><div><strong>My Media</strong><span>Personal library</span></div><ChevronDown size={15}/></div><nav>{navGroups.map(group=><div className="nav-group" key={group.label}><div className="nav-label">{group.label}</div>{group.items.map(item=><button key={item.id} className={'nav-item '+(page===item.id?'active':'')} onClick={()=>go(item.id)}><item.icon size={18}/><span>{item.id}</span>{item.id==='Downloads'&&<i className="nav-count">2</i>}</button>)}</div>)}</nav><div className="sidebar-bottom"><div className="connection-mini"><div className="connection-mini-top"><span className="pulse-dot"/> SERVICES</div><strong>{Object.keys(serviceConfigs).filter(k=>serviceConfigs[k]?.configured).length} services configured</strong><span>Live data loads from your services.</span><button onClick={()=>go('Settings')}>Set up services <ArrowRight size={13}/></button></div><button className={'nav-item '+(page==='Settings'?'active':'')} onClick={()=>go('Settings')}><Settings size={18}/><span>Settings</span></button><div className="sidebar-footer"><span>MEDIAHUB v1.0</span><span>MADE FOR YOUR MEDIA</span></div></div></aside><main className="main-area"><header className="topbar"><button className="mobile-menu" onClick={()=>setMobileNav(true)}><Menu/></button><div className="breadcrumb"><span>Workspace</span><ChevronRight size={14}/><strong>{page}</strong></div><div className="topbar-right"><div className="system-status"><span className="pulse-dot"/> Live services</div><button className="icon-button" onClick={()=>notify('You’re all caught up')}><Bell size={18}/></button><button className="top-avatar top-avatar-button" title="Sign out" onClick={signOut}>M</button></div></header><div className="page-content">{pages[page]}</div><footer className="main-footer"><span>MEDIAHUB <b>·</b> YOUR MEDIA, ONE PLACE</span><span>LIVE DATA <i/></span></footer></main>{serviceModalUI}{toast&&<div className="toast"><Check size={16}/>{toast}</div>}</div>
}

createRoot(document.getElementById('root')).render(<App/>)
