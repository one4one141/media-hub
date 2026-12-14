from pathlib import Path
p=Path("src/style.css")
s=p.read_text()
marker="/* Sonarr-style full-width calendar and title pages */"
if marker in s: raise SystemExit("Sonarr-style styles already exist.")
s += """
\n\n/* Sonarr-style full-width calendar and title pages */
.page-content:has(.calendar-page){width:100%;max-width:none;padding:26px 28px 48px}
.calendar-page .page-heading{align-items:center;margin-bottom:18px}
.calendar-page .page-heading h1{font-size:27px}
.calendar-page .calendar-nav{display:flex;align-items:center;gap:9px}
.calendar-nav>button:not(.btn){width:34px;height:34px;display:grid;place-items:center;border:1px solid #293649;border-radius:7px;background:#121b28;color:#cbd5e2}
.calendar-nav>button svg{width:17px}
.calendar-nav strong{font-size:12px;min-width:165px;text-align:center}
.calendar-page>.calendar-legend{display:flex;justify-content:flex-end;gap:17px;margin:0 0 10px;color:#94a2b5;font-size:9px}
.dot-downloaded{background:#64c9a8}
.sonarr-week{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));width:100%;min-height:650px;border:1px solid #293649;border-radius:9px;overflow:hidden;background:#101722}
.sonarr-day{min-width:0;display:flex;flex-direction:column;border-right:1px solid #293649}
.sonarr-day:last-child{border-right:0}
.sonarr-day>header{height:66px;flex:0 0 66px;display:grid;grid-template-columns:1fr auto;grid-template-rows:1fr 1fr;align-items:center;column-gap:7px;padding:10px 12px;background:#172231;border-bottom:1px solid #334154}
.sonarr-day>header span{font-size:9px;letter-spacing:.7px;color:#9baabd;font-weight:700;align-self:end}
.sonarr-day>header strong{grid-column:2;grid-row:1/3;font-size:24px;font-weight:500;color:#dfe7f1}
.sonarr-day>header small{font-size:9px;color:#8090a4;align-self:start}
.sonarr-day.is-today>header{background:#252746;box-shadow:inset 0 3px #8b7cf0}
.sonarr-day.is-today>header strong{color:#bcb3ff}
.sonarr-day-events{padding:7px;display:flex;flex-direction:column;gap:7px;flex:1;min-width:0}
.sonarr-event{width:100%;min-width:0;display:flex;align-items:flex-start;gap:7px;padding:6px;border:1px solid #344762;border-left:3px solid #78a8df;border-radius:6px;background:#1d2b40;color:#e6edf7;text-align:left;cursor:pointer;transition:background .15s,border-color .15s}
.sonarr-event:hover{background:#293b56;border-color:#718eb7}
.sonarr-event.movie{background:#392f25;border-color:#594832;border-left-color:#dfa65f}
.sonarr-event.movie:hover{background:#4a3b2b}
.sonarr-event.downloaded{border-left-color:#62c9a7}
.sonarr-event img{width:42px;height:60px;object-fit:cover;border-radius:3px;flex:0 0 42px;background:#0c131d}
.sonarr-event-copy{display:flex;flex-direction:column;gap:4px;min-width:0}
.sonarr-event-copy b{font-size:9px;line-height:1.25;white-space:normal;overflow-wrap:anywhere}
.sonarr-event-copy small{font-size:8px;line-height:1.3;color:#aebbd0;overflow-wrap:anywhere}
.day-empty{font-size:9px;color:#526176;text-align:center;padding:18px 2px}
.clickable-media{cursor:pointer}
.clickable-media:hover .poster{outline:2px solid #8878f3;outline-offset:2px}
.poster img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-1}
.title-detail-overlay{position:fixed;inset:0;z-index:35;background:#070b12f5;overflow-y:auto}
.title-detail-page{width:min(1500px,100%);margin:0 auto;padding:20px 30px 55px}
.title-back{display:inline-flex;align-items:center;gap:8px;padding:8px 0 17px;border:0;background:none;color:#aebbd0;font-size:11px;cursor:pointer}
.title-back:hover{color:white}
.title-hero{min-height:310px;display:flex;align-items:center;gap:27px;padding:28px;border:1px solid #303b4d;border-radius:10px;background-color:#172333;background-size:cover;background-position:center 35%;overflow:hidden}
.title-poster{width:174px;height:258px;object-fit:cover;flex:0 0 174px;border-radius:6px;box-shadow:0 12px 38px #0009;background:#0b111a}
.title-hero-copy{max-width:850px}
.title-hero-copy .eyebrow{color:#b7aaff}
.title-hero-copy h1{font:600 34px/1.1 Arial,Helvetica,sans-serif;letter-spacing:-.8px;margin:8px 0 13px}
.title-badges,.title-genres{display:flex;align-items:center;gap:7px;flex-wrap:wrap}
.title-badges span{font-size:9px;padding:5px 8px;border-radius:4px;background:#171e2bcc;border:1px solid #66748b66;color:#d9e2ee}
.title-hero-copy p{font-size:12px;line-height:1.7;color:#d0d8e4;max-width:800px;margin:14px 0}
.title-genres span{font-size:9px;color:#c4baff;background:#302c4d;padding:5px 8px;border-radius:4px}
.detail-stats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:18px 0 25px}
.detail-stats>div{display:flex;align-items:center;gap:13px;padding:13px 16px;background:#111a26;border:1px solid #293649;border-radius:7px}
.detail-stats b{font-size:22px;font-weight:600}
.detail-stats span{font-size:8px;letter-spacing:.8px;color:#8d9db1}
.detail-section{margin-top:25px}
.detail-section h2{font-size:17px;margin:0 0 13px}
.season-block{border:1px solid #2b394b;border-radius:8px;overflow:hidden;margin-bottom:13px}
.season-block h3{display:flex;align-items:center;gap:12px;margin:0;padding:13px 15px;background:#172231;font-size:12px}
.season-block h3 span{font-size:9px;color:#91a1b5;font-weight:400}
.episode-head,.episode-row{display:grid;grid-template-columns:75px minmax(160px,1fr) 150px 105px;gap:12px;align-items:center;padding:10px 14px;border-top:1px solid #253243}
.episode-head{background:#101722;color:#8393a8;font-size:8px;letter-spacing:.7px}
.episode-row>b{font-size:11px;color:#aebbd0}
.episode-row>div{display:flex;flex-direction:column;gap:4px;min-width:0}
.episode-row strong{font-size:10px}
.episode-row small{font-size:9px;color:#8292a7;line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.episode-row>span{font-size:9px;color:#aab7c9}
.episode-row em{font-style:normal;font-size:8px;font-weight:600}
.is-downloaded{color:#70d1b1}.is-missing{color:#e0b477}
.history-table{border:1px solid #293649;border-radius:8px;overflow:hidden}
.history-row{display:grid;grid-template-columns:180px 130px minmax(0,1fr);gap:12px;padding:11px 14px;border-bottom:1px solid #253243;font-size:9px;color:#aab8ca}
.history-row:last-child{border-bottom:0}
.history-row b{color:#dce5f1}
.detail-muted{font-size:10px;color:#8292a7}
@media(max-width:1000px){.sonarr-week{grid-template-columns:repeat(7,minmax(145px,1fr));overflow-x:auto}.calendar-page{min-width:0}.calendar-page .page-heading{align-items:flex-start;flex-direction:column}.sonarr-week{min-height:550px}.sonarr-event img{width:35px;height:50px;flex-basis:35px}}
@media(max-width:700px){.page-content:has(.calendar-page){padding:20px 12px 35px}.calendar-nav{flex-wrap:wrap}.calendar-nav strong{min-width:130px;font-size:10px}.sonarr-week{overflow-x:auto;grid-template-columns:repeat(7,minmax(150px,1fr));min-height:540px}.title-detail-page{padding:12px 12px 35px}.title-hero{align-items:flex-start;padding:15px;gap:13px;min-height:0}.title-poster{width:105px;height:156px;flex-basis:105px}.title-hero-copy h1{font-size:23px}.title-hero-copy p{font-size:10px;line-height:1.5}.detail-stats{gap:6px}.detail-stats>div{padding:10px;gap:6px;flex-direction:column;align-items:flex-start}.detail-stats b{font-size:18px}.episode-head,.episode-row{grid-template-columns:34px minmax(120px,1fr) 82px 70px;gap:6px;padding:9px 7px}.episode-head{font-size:7px}.episode-row>span{font-size:8px}.episode-row strong{font-size:9px}.episode-row small{display:none}.history-row{grid-template-columns:110px 85px minmax(0,1fr);gap:7px;padding:9px;font-size:8px}}
"""
p.write_text(s)
print("Full-width seven-day calendar and Sonarr-inspired title detail styling installed.")
