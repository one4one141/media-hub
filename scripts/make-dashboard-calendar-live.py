from pathlib import Path

p = Path("src/main.jsx")
s = p.read_text()

def once(old, new, label):
    global s
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"Expected one match for {label}, found {count}")
    s = s.replace(old, new)

once("const calendarDays = Array.from({ length: 35 }, (_, i) => i - 2)\n", "", "static calendar days")
once("  const [month, setMonth] = useState('December 2026')", "  const [currentMonth, setCurrentMonth] = useState(() => new Date(new Date().getFullYear(), new Date().getMonth(), 1))", "calendar month state")
old_effect = """    const startDate = new Date(); startDate.setDate(1)
    const endDate = new Date(startDate.getFullYear(), startDate.getMonth()+1, 0)
    const iso = d => d.toISOString().slice(0,10)
    fetch('/api/calendar?start='+iso(startDate)+'&end='+iso(endDate)).then(async r => {
      const data = await r.json()
      if (!r.ok) throw new Error(data.detail || 'Calendar unavailable')
      setReleases(data.map(x => { const d = new Date(x.date); return {...x, day:d.toLocaleDateString('en-GB',{weekday:'short'}).toUpperCase(), date:String(d.getDate()).padStart(2,'0'), time:x.kind==='tv'?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}):'All day', color:x.kind==='tv'?'green':'sand'} }))
    }).catch(() => setReleases([]))
  }, [authState])"""
new_effect = """    const startDate = new Date(currentMonth.getFullYear(), currentMonth.getMonth(), 1)
    const endDate = new Date(currentMonth.getFullYear(), currentMonth.getMonth()+1, 0)
    const iso = d => d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')
    fetch('/api/calendar?start='+iso(startDate)+'&end='+iso(endDate)).then(async r => {
      const data = await r.json()
      if (!r.ok) throw new Error(data.detail || 'Calendar unavailable')
      setReleases(data.map(x => { const d = new Date(x.date); return {...x, dateKey:String(x.date || '').slice(0,10), day:d.toLocaleDateString('en-GB',{weekday:'short'}).toUpperCase(), date:String(d.getDate()).padStart(2,'0'), time:x.kind==='tv'?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}):'All day', color:x.kind==='tv'?'green':'sand'} }))
    }).catch(() => setReleases([]))
  }, [authState, currentMonth])"""
once(old_effect, new_effect, "calendar live data effect")

old_calendar = """  const Calendar = () => <><Header title="Release calendar" subtitle="Never miss a premiere, episode or movie release." action={<div className="segmented"><button className={calendarMode==='Month'?'active':''} onClick={()=>setCalendarMode('Month')}>Month</button><button className={calendarMode==='Week'?'active':''} onClick={()=>setCalendarMode('Week')}>Week</button><button className={calendarMode==='List'?'active':''} onClick={()=>setCalendarMode('List')}>List</button></div>}/><div className="calendar-toolbar"><div className="month-control"><button onClick={()=>setMonth('November 2026')}><ChevronLeft size={18}/></button><strong>{month}</strong><button onClick={()=>setMonth('January 2027')}><ChevronRight size={18}/></button></div><Button onClick={()=>setMonth('December 2026')}>Today</Button><div className="calendar-legend"><span><i className="dot dot-tv"/> TV</span><span><i className="dot dot-movie"/> Movies</span></div></div>{calendarMode==='List' ? <div className="upcoming-list">{releases.map(r=><div className="upcoming-row" key={r.title}><div className="upcoming-day"><b>{r.date}</b><span>{r.day}</span></div><div className={'release-icon '+r.color}>{r.kind==='tv'?<Tv/>:<Film/>}</div><div className="release-copy"><strong>{r.title}</strong><span>{r.detail}</span></div><span className="release-time">{r.time}</span></div>)}</div> : <div className="calendar-grid"><div className="calendar-weekdays">{['MON','TUE','WED','THU','FRI','SAT','SUN'].map(d=><span key={d}>{d}</span>)}</div>{calendarDays.map((d,i)=><div className={'calendar-cell '+(d<1||d>31?'muted':'')+(d===14?' today':'')} key={i}><span className="cell-date">{d<1?30+d:d>31?d-31:d}</span>{d===15&&<div className="calendar-event tv-event">The Last of Us</div>}{d===16&&<div className="calendar-event movie-event">The Batman</div>}{d===17&&<div className="calendar-event tv-event">Severance</div>}{d===19&&<div className="calendar-event movie-event">Dune: Messiah</div>}</div>)}</div>}</>"""
new_calendar = """  const Calendar = () => {
    const year = currentMonth.getFullYear()
    const monthIndex = currentMonth.getMonth()
    const monthLabel = currentMonth.toLocaleDateString('en-GB', {month:'long', year:'numeric'})
    const firstOffset = (new Date(year, monthIndex, 1).getDay() + 6) % 7
    const daysInMonth = new Date(year, monthIndex + 1, 0).getDate()
    const cells = Array.from({length: Math.ceil((firstOffset + daysInMonth) / 7) * 7}, (_, i) => {
      const day = i - firstOffset + 1
      const date = new Date(year, monthIndex, day)
      return {day, date, inMonth: day > 0 && day <= daysInMonth}
    })
    const moveMonth = amount => setCurrentMonth(new Date(year, monthIndex + amount, 1))
    const todayKey = (() => { const d = new Date(); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0') })()
    return <><Header title="Release calendar" subtitle="Live release dates from your Sonarr and Radarr libraries." action={<div className="segmented"><button className={calendarMode==='Month'?'active':''} onClick={()=>setCalendarMode('Month')}>Month</button><button className={calendarMode==='Week'?'active':''} onClick={()=>setCalendarMode('Week')}>Week</button><button className={calendarMode==='List'?'active':''} onClick={()=>setCalendarMode('List')}>List</button></div>}/><div className="calendar-toolbar"><div className="month-control"><button onClick={()=>moveMonth(-1)} aria-label="Previous month"><ChevronLeft size={18}/></button><strong>{monthLabel}</strong><button onClick={()=>moveMonth(1)} aria-label="Next month"><ChevronRight size={18}/></button></div><Button onClick={()=>setCurrentMonth(new Date(new Date().getFullYear(), new Date().getMonth(), 1))}>Today</Button><div className="calendar-legend"><span><i className="dot dot-tv"/> TV</span><span><i className="dot dot-movie"/> Movies</span></div></div>{calendarMode==='List' ? <div className="upcoming-list">{releases.length ? releases.map((r,i)=><div className="upcoming-row" key={(r.title||'release')+i}><div className="upcoming-day"><b>{r.date}</b><span>{r.day}</span></div><div className={'release-icon '+r.color}>{r.kind==='tv'?<Tv/>:<Film/>}</div><div className="release-copy"><strong>{r.title}</strong><span>{r.detail}</span></div><span className="release-time">{r.time}</span></div>) : <div className="empty-state">No releases found for this month. Check that Sonarr and Radarr are connected.</div>}</div> : <div className="calendar-grid"><div className="calendar-weekdays">{['MON','TUE','WED','THU','FRI','SAT','SUN'].map(d=><span key={d}>{d}</span>)}</div>{cells.map((cell,i)=>{const key=cell.date.getFullYear()+'-'+String(cell.date.getMonth()+1).padStart(2,'0')+'-'+String(cell.date.getDate()).padStart(2,'0');const events=releases.filter(r=>r.dateKey===key);return <div className={'calendar-cell '+(!cell.inMonth?'muted':'')+(key===todayKey?' today':'')} key={key}><span className="cell-date">{cell.date.getDate()}</span>{events.slice(0,3).map((event,j)=><div className={'calendar-event '+(event.kind==='tv'?'tv-event':'movie-event')} key={j} title={event.title+' · '+event.detail}>{event.title}</div>)}{events.length>3&&<span className="calendar-more">+{events.length-3} more</span>}</div>})}</div>}</>
  }"""
once(old_calendar, new_calendar, "calendar component")

once("{releases.slice(0,3).map(r=><div className=\"release-card\" key={r.title}>", "{releases.slice(0,3).map((r,i)=><div className=\"release-card\" key={(r.title||'release')+i}>", "dashboard release keys")
once("</div></section>\n       <section className=\"section-block\"><div className=\"section-title\"><div><h2>Recently added</h2>", "</div>{releases.length===0&&<div className=\"empty-state\">No upcoming releases returned by Sonarr or Radarr.</div>}</section>\n       <section className=\"section-block\"><div className=\"section-title\"><div><h2>Recently added</h2>", "dashboard empty release state")
once("{[movies[0],shows[0],movies[2],shows[1]].map(item=><MediaCard key={item.title} item={item}/>)}", "{[movies[0],shows[0],movies[2],shows[1]].filter(Boolean).map(item=><MediaCard key={item.title} item={item}/>)}", "dashboard safe recent media")
p.write_text(s)
print("Live dashboard and calendar update installed.")
