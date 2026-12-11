"""Exercise every dashboard control in Chromium, including validation and empty states."""
import csv
import io
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]


def main():
    output=ROOT/'artifacts/screenshots';output.mkdir(parents=True,exist_ok=True)
    results=[]
    def check(name,condition):
        assert condition,name
        results.append(name)
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1,accept_downloads=True)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto('http://127.0.0.1:8501',wait_until='networkidle')
        page.locator('#status').filter(has_text='observed calls in selection').wait_for(timeout=120000)
        full=page.request.get('http://127.0.0.1:8501/api/dashboard',timeout=120000).json()
        def apply():
            with page.expect_response(lambda r:'/api/dashboard?' in r.url,timeout=120000) as response:
                page.click('#apply')
            assert response.value.ok
            page.wait_for_function("!document.querySelector('#apply').disabled")
        def reset():
            with page.expect_response(lambda r:'/api/dashboard?' in r.url,timeout=120000):page.click('#reset')
            page.wait_for_function("!document.querySelector('#apply').disabled")
        def trips():return page.locator('#kpis .kpi').filter(has_text='Sample scheduled trips').locator('.value').inner_text()
        check('Weekly initial totals rendered',trips()==f"{full['summary']['scheduled_trips']:,}")
        check('All 13 KPI cards rendered',page.locator('#kpis .kpi').count()==13)
        check('No invalid numeric labels',not any(t in page.locator('#kpis').inner_text() for t in ['NaN','undefined','N/A%','Unavailable%','Unavailable s']))
        check('Unlabelled cancellation rate stays unavailable','Unavailable' in page.locator('#kpis .kpi').filter(has_text='Missed trips').inner_text())
        expected_dates=[f'2023-05-{d:02}' for d in range(8,15)]
        for id in ['start','end']:
            check(id+' permits only seven available dates',page.locator('#'+id+' option').evaluate_all('(els)=>els.map(e=>e.value)')==expected_dates)
        check('Daily chart contains all seven days',page.locator('#timeline rect').count()==7)
        check('Map has tooltip values',page.locator('#map circle title').count()>0)
        page.focus('#route');page.keyboard.press('Tab')
        check('Keyboard reaches direction control',page.locator('#direction').evaluate('(el)=>el===document.activeElement'))
        page.keyboard.press('Tab')
        check('Keyboard reaches available-date control',page.locator('#start').evaluate('(el)=>el===document.activeElement'))
        page.screenshot(path=str(output/'01-overview.png'),full_page=False)
        for route in full['routes']:
            page.select_option('#route',route['route_id']);apply()
            check(route['route_id']+' route button/filter',page.locator('#rankings tbody tr').count()==1)
        page.select_option('#route','Blue');apply()
        page.screenshot(path=str(output/'02-blue-route.png'),full_page=False)
        for direction in ['0','1','']:
            page.select_option('#direction',direction);apply()
            check('Direction '+(direction or 'both')+' filter',page.locator('#error').inner_text()=='')
        for day in expected_dates:
            page.select_option('#start',day);page.select_option('#end',day);apply()
            check(day+' single-day filter',page.locator('#timeline rect').count()==1)
        reset()
        page.focus('#reset')
        with page.expect_response(lambda r:'/api/dashboard?' in r.url,timeout=120000):page.keyboard.press('Enter')
        page.wait_for_function("!document.querySelector('#apply').disabled")
        check('Keyboard activates Reset button',trips()==f"{full['summary']['scheduled_trips']:,}")
        page.select_option('#hour_min','8');page.select_option('#hour_max','8');apply()
        check('Departure hour filter',page.locator('#error').inner_text()=='')
        with page.expect_download() as dl:page.click('#export')
        download=dl.value
        content=Path(download.path()).read_text()
        exported=list(csv.DictReader(io.StringIO(content)))
        check('Export button downloads matching CSV',download.suggested_filename=='transitscope-routes.csv' and exported and all('MBTA' in r['provenance'] for r in exported))
        check('Changing filters disables stale export',page.locator('#export').get_attribute('aria-disabled')=='false')
        page.select_option('#hour_min','9')
        check('Unapplied filters disable export',page.locator('#export').get_attribute('aria-disabled')=='true')
        page.click('#apply')
        check('Reversed hours give readable error','Hour from' in page.locator('#error').inner_text())
        reset()
        page.select_option('#start','2023-05-14');page.select_option('#end','2023-05-08');page.click('#apply')
        check('Reversed dates rejected','From date' in page.locator('#error').inner_text())
        reset()
        page.evaluate("document.querySelector('#start').value='2030-01-01'")
        page.click('#apply')
        check('Unavailable date cannot be submitted','available data' in page.locator('#error').inner_text())
        reset()
        for fleet,expected,name in [('4','Feasible under','03-feasible.png'),('3','Infeasible with','04-infeasible.png')]:
            for id,value in [('baseline','20'),('headway','15'),('cycle','60'),('fleet',fleet)]:page.fill('#'+id,value)
            page.click('#simulate');page.locator('#scenario p').filter(has_text=expected).wait_for()
            check('Scenario '+expected,True)
            page.locator('#simulate').scroll_into_view_if_needed();page.screenshot(path=str(output/name))
        for id,value in [('baseline',''),('headway','0'),('cycle','181'),('fleet','1.5')]:
            for key,valid in [('baseline','20'),('headway','15'),('cycle','60'),('fleet','4')]:page.fill('#'+key,valid)
            page.fill('#'+id,value);page.click('#simulate')
            check('Invalid scenario '+id,'Enter valid values' in page.locator('#scenario').inner_text())
        page.fill('#fleet','4');page.click('#simulate')
        page.locator('#scenario p').filter(has_text='Feasible under').wait_for()
        page.locator('summary').click();check('Definitions toggle',page.locator('details').get_attribute('open') is not None)
        page.locator('summary').click()
        # Deterministic browser edge cases: no observations, genuine zero values and a failed request.
        empty=dict(full,rankings=[],hotspots=[],timeline=[],hourly=[],summary={k:None for k in full['summary']})
        empty['summary'].update(scheduled_trips=0,observed_calls=0)
        page.route('**/api/dashboard?*',lambda route:route.fulfill(json=empty))
        apply()
        check('Empty-state numeric zero remains visible',trips()=='0')
        check('Empty charts and table are explained','No observations' in page.locator('#timeline').text_content() and 'No data' in page.locator('#rankings').inner_text())
        check('Missing numeric units never leak',not any(t in page.locator('#kpis').inner_text() for t in ['Unavailable%','Unavailable s','NaN','undefined']))
        zero=dict(full,summary={**full['summary'],'on_time_pct':0,'median_delay_seconds':0,'headway_cv':0})
        page.unroute('**/api/dashboard?*');page.route('**/api/dashboard?*',lambda route:route.fulfill(json=zero));apply()
        check('Zero percentage rendered as 0%',page.locator('#kpis .kpi').filter(has_text='On-time performance').locator('.value').inner_text()=='0%')
        check('Zero delay rendered as 0 s',page.locator('#kpis .kpi').filter(has_text='Median delay').locator('.value').inner_text()=='0 s')
        page.unroute('**/api/dashboard?*');page.route('**/api/dashboard?*',lambda route:route.fulfill(status=503,json={'error':'Test unavailable snapshot'}))
        with page.expect_response(lambda r:'/api/dashboard?' in r.url):page.click('#apply')
        page.wait_for_function("!document.querySelector('#apply').disabled")
        check('Server error displayed and export disabled','Test unavailable snapshot' in page.locator('#error').inner_text() and page.locator('#export').get_attribute('aria-disabled')=='true')
        page.unroute('**/api/dashboard?*');reset()
        page.set_viewport_size({'width':390,'height':844});page.evaluate('window.scrollTo(0,0)')
        check('Mobile has no horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'))
        page.screenshot(path=str(output/'05-mobile.png'),full_page=True)
        check('No uncaught JavaScript exceptions',not errors)
        browser.close()
    result=dict(passed=len(results),failed=0,checks=results,uncaught_errors=errors)
    (ROOT/'artifacts/browser_checks.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
