"""Report automated WCAG A/AA findings in isolated RECARE views."""
import http.server, threading, json, os
from playwright.sync_api import sync_playwright
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
results=[]
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (390,1440):
        page=browser.new_page(viewport={"width":width,"height":900})
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
        page.goto(base+"/")
        for view in ("resident","registration","staff","reports","settings"):
            if view=="resident": page.locator("#tab-res").click()
            elif view=="registration": page.locator('[data-act="nav"][data-val="register"]').click()
            elif view=="staff": page.locator("#tab-staff").click()
            else: page.evaluate("(v)=>staffNav(v)",view)
            page.add_script_tag(path=os.environ["AXE_JS"])
            audit=page.evaluate("""async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})""")
            violations=[{"id":v["id"],"impact":v["impact"],"targets":[n["target"] for n in v["nodes"]]} for v in audit["violations"]]
            result={"width":width,"view":view,"violations":violations}
            results.append(result)
            print(json.dumps(result,ensure_ascii=False))
        page.close()
    browser.close()
server.shutdown()
with open("recare-accessibility.json","w",encoding="utf-8") as f: json.dump(results,f,ensure_ascii=False,indent=2)
print("Audited",len(results),"view combinations; rule findings:",sum(len(r["violations"]) for r in results))

if any(r['violations'] for r in results):
    raise SystemExit('Accessibility rule violations detected; inspect JSON artifact.')
