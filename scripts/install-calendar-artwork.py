from pathlib import Path
p=Path('src/main.jsx')
s=p.read_text()
def once(old,new,label):
 global s
 n=s.count(old)
 if n!=1: raise SystemExit(f'Expected one match for {label}, found {n}')
 s=s.replace(old,new)
once("const calendarDays = Array.from({ length: 35 }, (_, i) => i - 2)\n", '', 'fixed calendar days')
once("  const [month, setMonth] = useState('December 2026')", "  const [currentMonth, setCurrentMonth] = useState(() => new Date(new Date().getFullYear(), new Date().getMonth(), 1))", 'month state')
old="""    const startDate = new Date(); startDate.setDate(1)
    const endDate = new Date(startDate.getFullYear(), startDate.getMonth()+1, 0)
    const iso = d => d.toISOString().slice(0,10)
    fetch('/api/calendar?start='+iso(startDate)+'&end='+iso(endDate)).then(async r => {
      const data = await r.json()
      if (!r.ok) throw new Error(data.detail || 'Calendar unavailable')
      setReleases(data.map(x => { const d = new Date(x.date); return {...x, day:d.toLocaleDateString('en-GB',{weekday:'short'}).toUpperCase(), date:String(d.getDate()).padStart(2,'0'), time:x.kind==='tv'?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}):'All day', color:x.kind==='tv'?'green':'sand'} }))
    }).catch(() => setReleases([]))
  }, [authState])"""
new="""    const startDate = new Date(currentMonth.getFullYear(), currentMonth.getMonth(), 1)
    const endDate = new Date(currentMonth.getFullYear(), currentMonth.getMonth()+1, 0)
    const iso = d => d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')
    fetch('/api/calendar?start='+iso(startDate)+'&end='+iso(endDate)).then(async r => {
      const data = await r.json()
      if (!r.ok) throw new Error(data.detail || 'Calendar unavailable')
      setReleases(data.map(x => { const d = new Date(x.date); const kind=x.kind==='tv'?'tv':'movie'; return {...x, dateKey:String(x.date||'').slice(0,10), day:d.toLocaleDateString('en-GB',{weekday:'short'}).toUpperCase(), date:String(d.getDate()).padStart(2,'0'), time:kind==='tv'?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit'}):'All day', color:kind==='tv'?'green':'sand', poster:'/api/tmdb/poster?kind='+kind+'&title='+encodeURIComponent(x.title||'') } }))
    }).catch(() => setReleases([]))
  }, [authState, currentMonth])"""
once(old,new,'live calendar effect')
start='  const Calendar = () => <>'
end='\n\n  const Downloads = () =>'
a=s.index(start); b=s.index(end,a)
cal="""  const Calendar = () => {
    const year=currentMonth.getFullYear(), monthIndex=currentMonth.getMonth()
    const monthLabel=currentMonth.toLocaleDateString('en-GB',{month:'long',year:'numeric'})
    const firstOffset=(new Date(year,monthIndex,1).getDay()+6)%7
    const daysInMonth=new Date(year,monthIndex+1,0).getDate()
    const today=new Date()
    const keyOf=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')
    const todayKey=keyOf(today)
    const monthCells=Array.from({length:Math.ceil((firstOffset+daysInMonth)/7)*7},(_,i)=>new Date(year,monthIndex,i-firstOffset+1))
    const weekStart=new Date(today);weekStart.setDate(today.getDate()-((today.getDay()+6)%7))
    const weekCells=Array.from({length:7},(_,i)=>{const d=new Date(weekStart);d.setDate(weekStart.getDate()+i);return d})
    const cells=calendarMode==='Week'?weekCells:monthCells
    const move=n=>setCurrentMonth(new Date(year,monthIndex+n,1))
    const eventCard=r=><div className={'calendar-event-card '+(r.kind==='tv'?'tv':'movie')} key={(r.title||'release')+r.dateKey+r.detail}><img className='calendar-poster' src={r.poster} alt='' loading='lazy' onError={e=>{e.currentTarget.style.visibility='hidden'}}/><div className='calendar-event-copy'><strong>{r.title}</strong><span>{r.detail}</span><small>{r.time}{r.status==='Downloaded'?' · Downloaded':''}</small></div></div>
    return <><Header title='Release calendar' subtitle='Your Sonarr and Radarr releases, with artwork at a glance.' action={<div className='segmented'><button className={calendarMode==='Month'?'active':''} onClick={()=>setCalendarMode('Month')}>Month</button><button className={calendarMode==='Week'?'active':''} onClick={()=>setCalendarMode('Week')}>Week</button><button className={calendarMode==='List'?'active':''} onClick={()=>setCalendarMode('List')}>List</button></div>}/><div className='calendar-toolbar'><div className='month-control'><button onClick={()=>move(-1)} aria-label='Previous month'><ChevronLeft size={18}/></button><strong>{calendarMode==='Week'?weekCells[0].toLocaleDateString('en-GB',{day:'numeric',month:'short'})+' – '+weekCells[6].toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):monthLabel}</strong><button onClick={()=>move(1)} aria-label='Next month'><ChevronRight size={18}/></button></div><Button onClick={()=>setCurrentMonth(new Date(today.getFullYear(),today.getMonth(),1))}>Today</Button><div className='calendar-legend'><span><i className='dot dot-tv'/> TV</span><span><i className='dot dot-movie'/> Movies</span><span><i className='dot dot-downloaded'/> Downloaded</span></div></div>{calendarMode==='List'?<div className='upcoming-list'>{releases.length?releases.map((r,i)=><div className='upcoming-row' key={(r.title||'release')+i}><div className='upcoming-day'><b>{r.date}</b><span>{r.day}</span></div><img className='calendar-list-poster' src={r.poster} alt='' loading='lazy' onError={e=>{e.currentTarget.style.visibility='hidden'}}/><div className='release-copy'><strong>{r.title}</strong><span>{r.detail}</span></div><span className='release-time'>{r.time}</span></div>):<div className='empty-state'>No releases found for this month. Check your Sonarr and Radarr connections.</div>}</div>:<div className={'calendar-grid '+(calendarMode==='Week'?'week-view':'month-view')}><div className='calendar-weekdays'>{['MON','TUE','WED','THU','FRI','SAT','SUN'].map(d=><span key={d}>{d}</span>)}</div>{cells.map(d=>{const key=keyOf(d),events=releases.filter(r=>r.dateKey===key);return <div className={'calendar-cell '+(d.getMonth()!==monthIndex&&calendarMode==='Month'?'muted':'')+(key===todayKey?' today':'')} key={key}><span className='cell-date'>{d.getDate()}</span><div className='calendar-cell-events'>{events.map(eventCard)}{!events.length&&calendarMode==='Week'&&<span className='calendar-no-events'>No releases</span>}</div></div>})}</div>}</>
  }"""
s=s[:a]+cal+s[b:]
p.write_text(s)
print('Calendar artwork and live week/month navigation installed.')
