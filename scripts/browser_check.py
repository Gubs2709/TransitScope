"""Real browser acceptance smoke checks and screenshots (optional Playwright)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]


def main():
    output=ROOT/'artifacts/screenshots';output.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:8501',wait_until='networkidle')
        page.locator('#status').filter(has_text='observed calls in selection').wait_for()
        assert 'MBTA' in page.locator('#provenance').inner_text()
        assert page.locator('#kpis .kpi').filter(has_text='Sample scheduled trips').inner_text().endswith('253')
        assert 'Unavailable' in page.locator('#kpis').inner_text()
        page.screenshot(path=str(output/'01-overview.png'))
        page.select_option('#route','Blue');page.click('#apply');page.wait_for_load_state('networkidle')
        page.wait_for_function("document.querySelectorAll('#rankings tbody tr').length === 1")
        assert page.locator('#kpis .kpi').filter(has_text='Sample scheduled trips').inner_text().endswith('51')
        page.screenshot(path=str(output/'02-blue-route.png'))
        for fleet,expected,name in [('4','Feasible under','03-feasible.png'),('3','Infeasible with','04-infeasible.png')]:
            page.fill('#baseline','20');page.fill('#headway','15');page.fill('#cycle','60');page.fill('#fleet',fleet)
            page.click('#simulate')
            page.locator('#scenario p').filter(has_text=expected).wait_for()
            page.locator('#simulate').scroll_into_view_if_needed()
            page.screenshot(path=str(output/name))
        page.set_viewport_size({'width':390,'height':844})
        page.evaluate('window.scrollTo(0,0)');page.screenshot(path=str(output/'05-mobile.png'))
        assert not errors,errors
        browser.close()
    print('Browser checks passed; screenshots in',output)


if __name__=='__main__':main()
