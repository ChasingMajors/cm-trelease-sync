"""Weekly Topps checklist link scan: collect official Topps CDN checklist PDF links.
Output: data/topps-checklist-links.json  [{name, url, first_seen, source_page}]"""
import json, os, re, sys
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
PAGES = ["https://www.topps.com/pages/checklists"]
CDN = re.compile(r"^https://cdn\.shopify\.com/s/files/1/0662/9749/5709/files/[^#\s]+\.pdf(\?[^#\s]*)?$", re.I)
OUT = "data/topps-checklist-links.json"
def clean(s): return re.sub(r"\s+", " ", (s or "")).replace("\u00ae", "").replace("\u2122", "").strip()
def main():
    probe = "--probe" in sys.argv
    found, report = {}, []
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36")
        for url in PAGES:
            r = page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(4000)
            for _ in range(15):  # lazy-loaded lists
                page.mouse.wheel(0, 4000); page.wait_for_timeout(500)
            links = page.eval_on_selector_all("a[href]", "els=>els.map(e=>({href:e.href,text:e.innerText||e.getAttribute('aria-label')||e.title||''}))")
            pdfs = [l for l in links if CDN.match(l["href"])]
            report.append({"page": url, "status": r.status if r else None, "title": page.title(), "anchors": len(links), "cdn_pdfs": len(pdfs)})
            for l in pdfs:
                key = l["href"].split("?")[0]
                if key not in found: found[key] = {"name": clean(l["text"]), "url": l["href"], "source_page": url}
        b.close()
    print(json.dumps({"pages": report, "unique_pdfs": len(found), "sample": list(found.values())[:8]}, indent=1))
    if probe or not found: return 0 if found else 1
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    prior = {}
    if os.path.exists(OUT):
        for e in json.load(open(OUT)): prior[e["url"].split("?")[0]] = e
    for key, e in found.items():
        e["first_seen"] = prior.get(key, {}).get("first_seen", now); e["last_seen"] = now
        prior[key] = {**prior.get(key, {}), **e}
    os.makedirs("data", exist_ok=True)
    rows = sorted(prior.values(), key=lambda e: (e["first_seen"], e["url"]))
    open(OUT, "w").write(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
    return 0
if __name__ == "__main__": sys.exit(main())
