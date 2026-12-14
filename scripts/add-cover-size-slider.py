#!/usr/bin/env python3
"""Add a persistent cover-size slider to the Movies and TV library toolbars."""
from pathlib import Path

main = Path("src/main.jsx")
styles = Path("src/style.css")
m = main.read_text()
c = styles.read_text()

def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected one match for {label}; found {count}. No files changed.")
    return source.replace(old, new, 1)

m2 = replace_once(
    m,
    "  const [filter, setFilter] = useState('All')",
    """  const [filter, setFilter] = useState('All')
  const [coverSize, setCoverSize] = useState(() => {
    const saved = Number(localStorage.getItem('mediahub-cover-size'))
    return Number.isFinite(saved) && saved >= 130 && saved <= 320 ? saved : 210
  })
  useEffect(() => {
    localStorage.setItem('mediahub-cover-size', String(coverSize))
  }, [coverSize])""",
    "cover size state"
)

m2 = replace_once(
    m2,
    '<button className="filter-chip" onClick={()=>notify(\'More library filters will be available with the live services\')}><SlidersHorizontal size={14}/> Filters</button></div>{liveErrors[tv?',
    """<button className="filter-chip" onClick={()=>notify('More library filters will be available with the live services')}><SlidersHorizontal size={14}/> Filters</button><label className="cover-size-control"><span>Cover size</span><input aria-label="Cover art size" type="range" min="130" max="320" step="10" value={coverSize} onChange={e=>setCoverSize(Number(e.target.value))}/><strong>{coverSize}px</strong></label></div>{liveErrors[tv?""",
    "library cover size slider"
)

m2 = replace_once(
    m2,
    '<div className="media-grid library-grid">',
    '<div className="media-grid library-grid" style={{"--cover-size":coverSize+"px"}}>',
    "library grid size binding"
)

marker = "/* Persistent cover size control */"
if marker not in c:
    c += """

/* Persistent cover size control */
.library-grid {
  grid-template-columns: repeat(auto-fill, minmax(min(var(--cover-size, 210px), 100%), 1fr));
}
.cover-size-control {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  margin-left: auto;
  color: #9aa8b8;
  font-size: 10px;
  white-space: nowrap;
}
.cover-size-control input {
  width: 105px;
  accent-color: #9a8cff;
  cursor: pointer;
}
.cover-size-control strong {
  min-width: 39px;
  color: #dce3ed;
  font-size: 10px;
  font-weight: 600;
}
@media(max-width:760px) {
  .cover-size-control {
    flex: 1 1 100%;
    justify-content: flex-end;
    margin: 5px 0 0;
  }
  .cover-size-control input { width: min(42vw, 150px); }
}
"""
    styles.write_text(c)
main.write_text(m2)
print("Persistent cover-size slider installed.")
print("The chosen size is saved in this browser and shared by Movies and TV Shows.")
