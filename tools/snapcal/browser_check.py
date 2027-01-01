"""CI smoke test with the runner's installed Chrome."""
import threading
from playwright.sync_api import sync_playwright
from dashboard import server

with server() as http, sync_playwright() as p:
    threading.Thread(target=http.serve_forever,daemon=True).start()
    browser=p.chromium.launch(channel="chrome")
    page=browser.new_page(viewport={"width":1200,"height":1100})
    errors=[]
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.goto("http://"+http.host)
    page.wait_for_selector("#results")
    assert "400 cells" in page.inner_text("#state")
    page.screenshot(path="results/dashboard.png",full_page=True)
    for name in ("home","mode","direction","view"):
        page.select_option("#"+name,index=1)
    page.locator("#angle").press("ArrowRight")
    page.locator("#xy").hover()
    assert "ΔX" in page.inner_text("#xyinfo")
    page.screenshot(path="results/relief.png",full_page=True)
    assert "24.5" in page.inner_text("#comparison")
    assert page.locator("#field button").count()==81
    assert "186.5" in page.inner_text("#locations")
    page.locator("#field button").last.click()
    assert "300, 20" in page.inner_text("#probe")
    page.locator("#field").locator("xpath=../../..").screenshot(path="results/station.png")
    page.select_option("#rotation","stable")
    assert "43.8" in page.inner_text("#locations")
    page.select_option("#layout","four")
    page.select_option("#head","CNC")
    page.select_option("#refs","8")
    assert "10.9" in page.inner_text("#comparison")
    for method in ("raw","bed","tool"):
        page.select_option("#method",method)
        page.locator("#swap").hover(position={"x":100+10*len(method),"y":100})
        assert "ΔX" in page.inner_text("#swapinfo")
    page.locator("#swap").locator("xpath=..").locator("xpath=..").screenshot(path="results/swaps.png")
    page.click("#inspect")
    page.wait_for_selector("#metrology")
    assert "Runout TIR" in page.inner_text("#measurements")
    assert "Gates · stop" in page.inner_text("#grows")
    page.select_option("#gmodel","ideal")
    assert "—" in page.inner_text("#grows")
    page.locator("#gates").screenshot(path="results/gates.png")
    page.locator("#frame").press("ArrowRight")
    assert page.inner_text("#degrees")=="30°"
    page.select_option("#cutter","large")
    page.select_option("#scene","corrected")
    page.click("#inspect")
    page.wait_for_selector("#metrology")
    page.wait_for_function("document.querySelector('#bottom').naturalWidth===256 && document.querySelector('#side').naturalHeight===384")
    page.locator("#inspection").screenshot(path="results/inspection.png")
    page.select_option("#scene","chip")
    page.click("#inspect")
    page.wait_for_function("document.querySelector('#istate').innerText.includes('Blocked')")
    assert not page.is_visible("#metrology")
    page.select_option("#fault",index=1)
    page.click("#run")
    page.wait_for_function("document.querySelector('#state').innerText.includes('Blocked')")
    with page.expect_download() as download:
        page.click("#download")
    assert download.value.suggested_filename.endswith(".json")
    page.set_viewport_size({"width":390,"height":850})
    assert page.evaluate("document.body.scrollWidth") <= 390
    assert not errors,errors
    browser.close()
    http.shutdown()
