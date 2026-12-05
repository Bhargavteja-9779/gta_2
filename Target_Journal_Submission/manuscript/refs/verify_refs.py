"""Fetch and verify every reference by DOI from Crossref; writes references_verified.json."""
import json, sys, time, urllib.request, urllib.parse
DOIS = sys.argv[1:] if len(sys.argv) > 1 else [l.strip() for l in open("dois.txt") if l.strip() and not l.startswith("#")]
out = {}
for d in DOIS:
    try:
        m = json.loads(urllib.request.urlopen("https://api.crossref.org/works/" + urllib.parse.quote(d), timeout=30).read())["message"]
        au = [(a.get("family", a.get("name", "")), "".join(p[0] for p in a.get("given", "").replace("-", " ").split())) for a in m.get("author", [])]
        yr = (m.get("published-print") or m.get("published-online") or m.get("issued"))["date-parts"][0][0]
        out[d] = {"ok": True, "authors": au, "year": yr, "title": m.get("title", [""])[0], "journal": (m.get("container-title") or [""])[0],
                  "short_journal": (m.get("short-container-title") or [""])[0], "volume": m.get("volume", ""), "issue": m.get("issue", ""),
                  "pages": m.get("page", m.get("article-number", "")), "type": m.get("type")}
        print("OK ", d, yr, au[0][0] if au else "", "|", out[d]["title"][:80], "|", out[d]["journal"][:40])
    except Exception as e:
        out[d] = {"ok": False, "error": str(e)}; print("FAIL", d, e)
    time.sleep(0.6)
json.dump(out, open("references_verified.json", "w"), indent=1)
