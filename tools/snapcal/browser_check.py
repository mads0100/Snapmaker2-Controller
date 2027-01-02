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
    assert "51.2%" in page.inner_text("#saving")
    page.select_option("#pitch","auto")
    assert "457 points" in page.inner_text("#scaninfo")
    page.locator("#density").screenshot(path="results/glass-density.png")
    page.locator("#delay").press("Home")
    assert page.inner_text("#ms")=="0 ms"
    page.select_option("#piece","pcb")
    page.select_option("#pitch","exact")
    assert "467 points" in page.inner_text("#scaninfo")
    page.locator("#delay").evaluate("el=>{el.value=150;el.dispatchEvent(new Event('input'))}")
    assert "75.1%" in page.inner_text("#saving")
    page.locator("#density").screenshot(path="results/pcb-density.png")
    page.select_option("#piece","glass")
    page.select_option("#pitch","2")
    assert "14.3" in page.inner_text("#scores")
    page.locator("#pathlab").screenshot(path="results/glass.png")
    page.click("#play")
    page.wait_for_function("Number(document.querySelector('#travel').value)>115")
    page.select_option("#follow","fixed")
    page.click("#play")
    assert page.inner_text("#play")=="Play"
    page.select_option("#piece","pcb")
    page.select_option("#pitch","5")
    page.locator("#travel").press("End")
    assert page.inner_text("#pct")=="100%"
    page.click("#rewind")
    assert page.inner_text("#pct")=="0%"
    page.select_option("#follow","adaptive")
    assert "6.0" in page.inner_text("#scores")
    page.locator("#travel").evaluate("el=>{el.value=625;el.dispatchEvent(new Event('input'))}")
    page.locator("#pathlab").screenshot(path="results/pcb.png")
    page.set_viewport_size({"width":390,"height":850})
    assert page.evaluate("document.body.scrollWidth") <= 390
    page.set_viewport_size({"width":1200,"height":1100})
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
    assert page.locator("#play").is_disabled()
    assert not page.is_visible("#playback")
    with page.expect_download() as download:
        page.click("#download")
    assert download.value.suggested_filename.endswith(".json")
    page.set_viewport_size({"width":390,"height":850})
    assert page.evaluate("document.body.scrollWidth") <= 390
    # Real dashboard HTTP against a loopback-only mock, no connection to hardware.
    import tempfile
    from test_snapwifi import Mock
    from guided import Guide
    mock = Mock()
    mock.pending = 0
    with tempfile.TemporaryDirectory() as tmp:
        http.guide = Guide(tmp,lambda ip:mock.client())
        page.goto("http://"+http.host+"/#guide")
        page.reload()
        page.wait_for_selector("#begin:enabled")
        page.fill("#address","192.168.1.50")
        page.click("#begin")
        page.wait_for_selector("#confirmed:enabled")
        assert not mock.calls
        for n in range(4):
            assert page.is_disabled("#advance")
            page.check("#confirmed")
            page.click("#advance")
            page.wait_for_function("n=>document.querySelector('#completed').value===n",arg=n+1)
        assert page.locator("#gallery p").count()==7
        assert "UNKNOWN" in page.inner_text("#gallery")
        page.screenshot(path="results/guide.png",full_page=True)
        page.reload()
        page.wait_for_selector("#preview")
        assert page.locator("#gallery p").count()==7
        page.click("#finish")
        page.wait_for_selector("#another")
        assert page.evaluate("document.body.scrollWidth") <= 390
    mock.close()
    assert not errors,errors
    browser.close()
    http.shutdown()
