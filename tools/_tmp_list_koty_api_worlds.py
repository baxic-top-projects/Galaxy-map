# -*- coding: utf-8 -*-
"""List live API systems with stem=Koty/Zergs and their inhabited worlds."""
from __future__ import annotations

import json
import urllib.request

BASE = "https://galaxyapi.baxic.ru"


def get(path: str):
    req = urllib.request.Request(
        BASE + path,
        headers={"User-Agent": "GalaxyMapCanonSync/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.load(resp)


def main() -> None:
    search = get("/api/v1/galaxy/search")["search"]
    for stem in ("Koty", "Zergs"):
        systems = [
            e
            for e in search
            if e.get("kind") == "system"
            and e.get("stem") == stem
            and str(e.get("id", "")).startswith(f"{stem}:")
        ]
        print(f"\n=== {stem} owned systems: {len(systems)} ===")
        inhabited_pool: list[tuple[str, str, str, str]] = []
        for s in sorted(systems, key=lambda x: x.get("nameEn") or x.get("token") or ""):
            sid = s["id"]
            try:
                detail = get("/api/v1/systems/" + urllib.parse.quote(sid, safe=""))
            except Exception as exc:
                print(sid, "detail FAIL", exc)
                continue
            worlds = detail.get("worlds") or []
            rows = []
            for w in worlds:
                tok = w.get("token") or w.get("nameEn") or "?"
                dest = bool(w.get("destroyed"))
                inhab = w.get("inhabited")
                if inhab is None:
                    inhab = not dest
                role = str(w.get("role") or "")[:50]
                rows.append((tok, inhab, dest, role))
                if inhab and not dest:
                    inhabited_pool.append(
                        (sid, s.get("nameEn") or s.get("token") or "", tok, w.get("nameRu") or tok)
                    )
            print(f"{sid} name={s.get('nameEn')} worlds={rows}")
        print(f"\n--- inhabited non-destroyed on {stem} ---")
        for sid, sname, tok, ru in inhabited_pool:
            print(f"  {sid} ({sname}) :: {tok} / {ru}")


if __name__ == "__main__":
    import urllib.parse

    main()
