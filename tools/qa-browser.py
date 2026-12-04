"""RE:CARE isolated prototype browser smoke checks. No production data."""
import http.server, threading
from playwright.sync_api import sync_playwright, expect
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
with sync_playwright() as p:
    browser=p.chromium.launch()
    for width in (320,390,768,1024,1440):
        page=browser.new_page(viewport={"width":width,"height":900})
        errors=[]
        page.on("pageerror",lambda err:errors.append(str(err)))
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
        page.goto(base+"/")
        for tab in ("tab-res","tab-staff","tab-res"):
            page.locator("#"+tab).click()
            expect(page.locator("#app")).not_to_be_empty()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth+1"),(width,tab)
            assert not errors,(width,tab,errors)
        page.reload()
        expect(page.locator("#app")).not_to_be_empty()
        assert not errors,(width,errors)
        print("PASS RECARE viewport",width)
        page.close()
    page=browser.new_page(viewport={"width":390,"height":900})
    page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base+"/") else r.abort())
    page.goto(base+"/")
    page.locator("#tab-res").click()
    page.locator('[data-act="nav"][data-val="register"]').click()
    expect(page.locator("#demographic-form")).to_be_visible()
    print("PASS registration_entry")
    page.locator("#tab-staff").click()
    page.locator("#tab-res").click()
    page.locator("#resident-login input[name=rid]").fill("A-0001")
    page.locator("#resident-login").evaluate("(f)=>f.requestSubmit()")
    expect(page.get_by_role("button",name="나의 QR 인식표",exact=True)).to_be_visible()
    page.get_by_role("button",name="내 지원내역",exact=True).click()
    expect(page.locator("#app")).not_to_be_empty()
    print("PASS seeded_resident_history")
    page.locator("#tab-staff").click()
    expect(page.locator("#app")).not_to_be_empty()
    page.close()
    browser.close()
server.shutdown()
