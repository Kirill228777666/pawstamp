"""Exercise a new photo, an uncertain cutout, user-guided reanalysis and a reversible edit."""
from pathlib import Path
from browser import inspect, ROOT
import argparse,hashlib,json
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
def test(opts):
    target=(ROOT/'portable/index.html').as_uri() if opts.url=='file' else opts.url
    host=urlparse(target)
    assert host.scheme=='file' or host.hostname in ['localhost','127.0.0.1']
    source=Path(opts.photo).resolve()
    out=Path(opts.out)
    out.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as pw:
        browser=getattr(pw,opts.engine).launch(headless=True)
        ctx=browser.new_context(viewport={'width':opts.w,'height':opts.h},has_touch=opts.w<700,
          reduced_motion='reduce',locale='en-GB')
        p=ctx.new_page()
        p.set_default_timeout(12000)
        data=dict(browser=browser.version,views=[],axe=[],accessibility_scans=0,errors=[],unexpected_hosts=[],
            photo=hashlib.sha256(source.read_bytes()).hexdigest())
        p.on('pageerror',lambda e:data['errors'].append(str(e)))
        p.on('request',lambda r:data['unexpected_hosts'].append(urlparse(r.url).netloc)
             if r.url.startswith(('http:','https:')) and urlparse(r.url).netloc!=host.netloc else None)
        def snap(stage):
            inspect(p,stage,opts.axe,data,out,True)
        def get(sel):return p.locator(sel)
        def click(sel):get(sel).click()
        def screen():return hashlib.sha256(get('.stamp-wrap canvas').evaluate('c=>c.toDataURL()').encode()).hexdigest()
        def select(x,y):
            canvas=get('.focus-photo canvas')
            r=canvas.bounding_box()
            pt={'x':x*r['width'],'y':y*r['height']}
            if opts.w<700:canvas.tap(position=pt)
            else:canvas.click(position=pt)
        def run():
            click('.focus-pick .primary')
            get('.focus-result').wait_for()
        try:
            p.goto(target,wait_until='load',timeout=65000)
            get('input[type=file]').set_input_files(str(source))
            get('.edit-fields').wait_for(timeout=65000)
            if opts.ms:click('.language')
            get('input[type=text]').fill('Kaya & Teh')
            get('.message textarea').fill('Together at last.')
            data['frame_default']=get('.notice .refine').is_visible()
            snap('duo')
            click('.toolbar button:first-child')
            click('.adjust-sliders summary')
            data['original']=get('.adjust-sliders .detail p').inner_text()
            assert 'PS-OI-01-' in data['original']
            click('.dialog-heading button')
            initial=screen()
            if data['frame_default']: click('.notice .refine')
            else:
                click('.toolbar button:first-child')
                click('.focus-link')
            select(.83,.64)
            snap('region')
            run()
            get('.focus-result .outline').last.wait_for()
            snap('suggested')
            click('.focus-result .link')
            get('.focus-pick input').first.fill('2.5')
            select(.84,.62)
            run()
            snap('closer')
            can_cut=get('.focus-result .outline').last.is_enabled()
            if can_cut:get('.focus-result .outline').last.click()
            click('.focus-result .primary')
            assert get('input[type=text]').input_value()=='Kaya & Teh' and get('.message textarea').input_value()=='Together at last.'
            assert screen()!=initial
            snap('after')
            click('.toolbar button:first-child')
            click('.adjust-sliders summary')
            data['refocused']=get('.adjust-sliders .detail p').inner_text()
            assert 'PS-OI-01-' in data['refocused']
            click('.focus-link')
            click('.restore')
            assert initial==screen()
            click('.toolbar button:first-child')
            click('.focus-link')
            select(.25,.55)
            run()
            p.keyboard.press('Escape')
            p.wait_for_selector('dialog[open]',state='detached')
            assert initial==screen()
            click('.toolbar button:nth-child(2)')
            assert get('canvas.original').is_visible()
            click('.toolbar button:nth-child(2)')
            assert initial==screen()
            data['cut_enabled']=can_cut
            data['complete']=True
            print('Routing',data['frame_default'],data['original'].split('.')[0],data['refocused'].split('.')[0],flush=True)
            assert not data['errors'] and not data['unexpected_hosts'] and not data['axe']
        except Exception as e:
            data['failure']=str(e)[:400]
            p.screenshot(path=out/'failure.png',full_page=True)
            raise
        finally:
            (out/'results.json').write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
            browser.close()
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--url',default='http://127.0.0.1:4189/')
    a.add_argument('--photo',required=True)
    a.add_argument('--w',type=int,default=1440)
    a.add_argument('--h',type=int,default=900)
    a.add_argument('--engine',default='chromium',choices=['chromium','firefox'])
    a.add_argument('--out',required=True)
    a.add_argument('--ms',action='store_true')
    a.add_argument('--axe',action='store_true')
    test(a.parse_args())
