#!/usr/bin/env python3
"""Give MediaHub artwork a consistent portrait DVD/Blu-ray cover shape."""
from pathlib import Path

styles = Path("src/style.css")
css = styles.read_text()
marker = "/* DVD-style portrait artwork */"

if marker in css:
    print("DVD-style artwork sizing is already installed.")
else:
    css += """

/* DVD-style portrait artwork */
.poster-wrap {
  aspect-ratio: 2 / 3;
  width: 100%;
  overflow: hidden;
  border-radius: 9px;
  background: #182431;
}
.tmdb-poster {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
  border-radius: 9px;
  background: #182431;
}
.poster {
  width: 100%;
  height: 100%;
  aspect-ratio: 2 / 3;
  border-radius: 9px;
}
"""
    styles.write_text(css)
    print("DVD-style portrait artwork sizing installed.")
