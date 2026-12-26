"""Opt-in browser acceptance. Only opens a loopback deployment or the built portable HTML."""
import argparse, csv, io, json, os, struct, time
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
def inspect(page,stage,axe,report,out,shots):
    page.wait_for_timeout(120)
    page.evaluate("document.fonts.ready")
    record=page.evaluate("""() => {
      const dlg=document.querySelector('dialog[open]');
      const rect=el=>el.getBoundingClientRect();
      let targets=Array.from((dlg||document).querySelectorAll('button,summary,a,select,input[type=text]')).filter(el=>el.checkVisibility?.()??true)
          .filter(el=>rect(el).width>0&&rect(el).height>0);
      return {viewport:[innerWidth,innerHeight],size:[document.documentElement.scrollWidth,document.documentElement.scrollHeight],
      overflows:targets.filter(n=>rect(n).left< -2||rect(n).right>innerWidth+2).map(n=>n.innerText.slice(0,40)),
      dialogOverflow:dlg?dlg.scrollWidth-dlg.clientWidth:0,snippet:(dlg||document.querySelector('main')).innerText.slice(0,1800)};
    }""")
    record['stage']=stage
    report['views'].append(record)
    if shots:page.screenshot(path=out/(stage+'.png'),full_page=True,animations='disabled')
    assert record['size'][0]<=record['viewport'][0]+1 and not record['overflows'] and record['dialogOverflow']<3,(stage,record)
    if axe:
        if not page.evaluate("!!window.axe"):
            page.add_script_tag(path=str(ROOT/'node_modules'/'axe-core'/'axe.min.js'))
        errors=page.evaluate("""async()=>(await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})).violations.map(v=>({id:v.id,impact:v.impact,items:v.nodes.map(o=>[o.target,o.failureSummary?.slice(0,220)])}))""")
        if errors:report['axe'].append([stage,errors])
        report['accessibility_scans']+=1
    print(stage,record['size'],'ok',flush=True)
def main(opt):
    out=Path(opt.out);out.mkdir(exist_ok=True,parents=True)
    target=opt.url
    if target=='file':target=(ROOT/'portable/index.html').as_uri()
    parsed=urlparse(target)
    assert parsed.scheme=='file' or (parsed.scheme=='http' and parsed.hostname in ('localhost','127.0.0.1'))
    name=opt.browser
    report=dict(mode=parsed.scheme,browser=name,views=[],axe=[],accessibility_scans=0,commands=[],errors=[],unexpected_hosts=[],wrong_status=[],external_assets=0)
    with sync_playwright() as pw:
        browser=pw.firefox.launch(headless=True) if name=='firefox' else pw.chromium.launch(headless=True,**({'channel':'msedge'} if name=='edge' else {}))
        report['version']=browser.version
        ctx=browser.new_context(viewport={'width':opt.width,'height':opt.height},accept_downloads=True,
                                locale='en-GB',reduced_motion="reduce",has_touch=opt.width<=780)
        p=ctx.new_page()
        p.set_default_timeout(16000)
        def record(req):
            if req.url.startswith(('blob:','data:','file:')):return
            u=urlparse(req.url)
            if u.netloc!=parsed.netloc:report['unexpected_hosts'].append(u.netloc)
            if req.method=='POST':
                assert u.path.endswith('/api/demo')
                command=req.post_data_json
                assert isinstance(command,dict)
                ok={'id','action','target'} if command['action'] in ('pay','refund') else {'id','action','amount','expected','fund'}
                assert set(command)==ok
                assert 'PRIVATE TEST' not in req.post_data
                report['commands'].append(command['action'])
            if u.path.endswith(('.onnx','.bin')):report['external_assets']+=1
        p.on('pageerror',lambda m:report['errors'].append(str(m)[:320]))
        p.on('request',record)
        p.on('response',lambda r:report['wrong_status'].append([r.status,r.url[:110]]) if r.status>=400 else None)
        def v(key,axs=opt.axe):inspect(p,key,axs,report,out,opt.shots)
        def click(s):p.locator(s).click()
        def nav(i):
            if p.locator('.mobile-menu').is_visible():
                click('.mobile-menu');p.locator('.menu-list button').nth(i).click()
            else:p.locator('.desktop-nav button').nth(i).click()
        def dismiss():
            p.keyboard.press('Escape');p.locator('dialog').wait_for(state='detached')
        def choose(path):
            with p.expect_file_chooser() as z:
                if p.locator('.photo').count():click('.photo')
                else:p.locator('.toolbar button').last.click()
            z.value.set_files(path)
        def download(button,file):
            with p.expect_download(timeout=20000) as dl:button.click()
            dl.value.save_as(out/file)
            return (out/file).read_bytes()
        def check_png(file,w,h):
            assert file[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',file[16:24])==(w,h)
            assert all(t not in file for t in (b'eXIf',b'iTXt',b'tEXt'))
        try:
            p.goto(target,wait_until='load',timeout=65000)
            p.wait_for_selector('header')
            v('home')
            nav(0);v('info');dismiss()
            nav(2);p.get_by_text('Your album is empty.').wait_for();dismiss()
            nav(1);v('empty-funds')
            click('.kit-link')
            p.locator('.kit select').first.select_option('luna')
            p.locator('.kit select').last.select_option('thanks')
            v('campaign')
            if parsed.scheme=='http':
                addr=p.locator('.outgoing').get_attribute('href')
                assert addr.endswith('?fund=luna&occasion=thanks') and 'PRIVATE' not in addr
                download(p.locator('.kit .link').last,'invitation-qr.png')
                report['campaign']=addr
            click('.planner summary')
            results=p.locator('.planner .money')
            assert 'RM 328.00' in results.inner_text()
            p.locator('.planner input').nth(2).fill('100')
            assert 'RM 428.00' in results.inner_text()
            p.locator('.planner input').first.fill('0')
            assert '− RM 40.00' in results.inner_text()
            p.locator('.planner input').first.fill('20')
            v('planner')
            click('.planner summary')
            click('.kit .primary')
            assert 'Luna' in p.locator('.referral').inner_text()
            choose(dict(name='broken.jpg',mimeType='image/jpeg',buffer=b'unreadable'))
            p.locator('.err').wait_for()
            assert 'JPG' in p.locator('.err').inner_text()
            click('.err button')
            choose(dict(name='empty.jpg',mimeType='image/jpeg',buffer=b''))
            p.locator('.err').wait_for()
            assert '16 MB' in p.locator('.err').inner_text()
            click('.err button')
            start=time.perf_counter()
            p.locator('.samples button').first.click()
            p.locator('form.edit-fields').wait_for(timeout=62000)
            report['first_preview_s']=round(time.perf_counter()-start,3)
            assert 'Thank you' in p.locator('textarea').input_value()
            v('editor')
            p.locator('.toolbar button').nth(1).click()
            assert p.locator('canvas.original').is_visible()
            p.locator('.toolbar button').nth(1).click()
            p.locator('.toolbar button').first.click()
            click('.adjust-sliders summary')
            text=p.locator('.adjust-sliders .detail p').inner_text()
            report['model_details']=text
            assert 'PS-OI-01-' in text and 'quality estimate' in text,text
            v('adjust')
            p.locator('.adjust-sliders .outline').nth(1).click()
            assert p.locator('.adjust-sliders .outline').nth(1).get_attribute('aria-pressed')=='true'
            v('fit-photo')
            click('.adjust-sliders .outline:last-child')
            slider=p.locator('input[type=range]').first
            slider.focus()
            slider.press('ArrowRight')
            assert float(slider.input_value())>1
            click('.adjust-sliders .primary')
            p.locator('input[type=text]').fill('')
            p.locator('textarea').fill('')
            click('form .primary')
            assert 'name' in p.locator('[role=alert]').last.inner_text()
            p.locator('input[type=text]').fill('Biru 🐾')
            p.locator('textarea').fill('PRIVATE TEST '+'🐕'*115)
            assert '100/100' in p.locator('small').last.inner_text()
            p.locator('textarea').fill('PRIVATE TEST\nThank you for helping us.')
            p.locator('.swatch').nth(2).click()
            click('.back')
            click('dialog .link')
            assert p.locator('input[type=text]').input_value()=='Biru 🐾'
            click('.language')
            assert p.locator('html').get_attribute('lang')=='ms'
            assert 'PRIVATE TEST' in p.locator('textarea').input_value()
            v('malay')
            click('.language')
            if opt.fresh:
                old=p.locator('.stamp-wrap canvas').evaluate('(e)=>e.toDataURL().slice(-96)')
                choose(str(Path(opt.fresh).resolve()))
                p.wait_for_function("(old)=>document.querySelector('.stamp-wrap canvas')?.toDataURL().slice(-96)!==old",arg=old)
                assert p.locator('input[type=text]').input_value()=='Biru 🐾'
                assert 'PRIVATE TEST' in p.locator('textarea').input_value()
                report['uploaded_jpeg']=True
                v('new-photo')
            click('form .preview');v('preview');click('dialog .primary')
            assert p.locator('input[name=fund]:checked').get_attribute('value')=='luna'
            v('checkout')
            p.locator('input[name=fund]').nth(2).check()
            custom=p.locator('.gift-side input')
            for invalid in ['4.99','0','500.01','5e1','xyz','-2','5.555']:
                custom.fill(invalid);assert p.locator('.gift-side .primary').is_disabled()
            custom.fill('12,34')
            assert p.locator('.net dd').inner_text()=='RM 20.97'
            click('.decline')
            p.get_by_text('Demo payment declined.',exact=False).wait_for()
            v('decline')
            p.locator('.choice-row button').nth(1).click()
            click('.gift-side .primary');p.locator('.save-actions .primary:enabled').wait_for()
            assert p.locator('.receipt em').inner_text()=='RM 28.40' and 'Rescue network' in p.locator('.receipt').inner_text()
            v('success')
            card=download(p.locator('.save-actions .primary'),'card.png')
            stamp=download(p.locator('.file-buttons .link').first,'stamp.png')
            check_png(card,2880,2040);check_png(stamp,1360,1960)
            # Exercise the manual sharing dialog without invoking an operating-system share target.
            p.evaluate("Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>false})")
            click('.save-actions .outline')
            v('chat-save')
            chat=download(p.locator('.chat-actions .primary'),'chat.jpg')
            assert chat[:2]==b'\xff\xd8' and b'Exif' not in chat and len(chat)<len(card)
            report['chat_jpg_bytes']=len(chat)
            report['postcard_png_bytes']=len(card)
            dismiss()
            p.locator('.file-buttons .link').last.click()
            p.get_by_text('Added to album',exact=True).wait_for()
            nav(2);p.locator('.album-grid img').wait_for()
            v('album');dismiss()
            p.locator('.receipt>.link').first.click()
            click('dialog .detail summary')
            p.locator('dialog .detail button.outline').first.click()
            v('refund')
            click('dialog .primary')
            p.get_by_text('Refunded',exact=True).wait_for()
            click('dialog .export')
            v('ledger')
            raw=download(p.locator('dialog .export'),'ledger.csv')
            rows=list(csv.DictReader(io.StringIO(raw.decode())))
            assert [r['action'] for r in rows]==['decline','gift','refund']
            assert rows[-1]['operator_loss_sen']=='160' and rows[1]['held_delta_sen']=='2840'
            assert all(sum(int(r[c]) for r in rows)==0 for c in ('donor_delta_sen','sponsor_delta_sen','held_delta_sen'))
            dismiss()
            p.reload(wait_until='load',timeout=40000)
            nav(2);p.locator('.album-grid img').wait_for()
            assert download(p.locator('.album-grid article .link').first,'resaved.png')==card
            click('.album-grid .iconbtn')
            p.get_by_role('button',name='Delete from album').click()
            p.get_by_text('Your album is empty.').wait_for()
            dismiss()
            nav(1);p.get_by_text('Refunded',exact=False).wait_for();dismiss()
            p.locator('.samples button').nth(1).click()
            click('form .primary')
            click('.gift-side .primary')
            p.locator('.receipt>.link').first.click()
            click('dialog .detail summary')
            p.locator('dialog .detail button.outline').last.click()
            click('dialog .primary')
            p.get_by_text('Paid out',exact=True).wait_for()
            assert p.locator('dialog .detail').count()==0
            click('dialog .export')
            raw=download(p.locator('dialog .export'),'settled.csv')
            rows=list(csv.DictReader(io.StringIO(raw.decode())))
            assert [r['action'] for r in rows]==['decline','gift','refund','gift','pay']
            assert rows[-1]['settled_delta_sen']=='2840'
            dismiss()
            p.locator('.receipt>.link').last.click()
            assert p.locator('.intro').is_visible()
            if report['commands']:
                assert report['commands']==['decline','gift','refund','gift','pay']
            if parsed.scheme=='file':assert not report['commands'] and report['external_assets']==0
            assert not report['errors'] and not report['unexpected_hosts'] and not report['wrong_status']
            report['complete']=True
        except Exception as e:
            report['failure']=str(e)[:800]
            try:p.screenshot(path=out/'failure.png',full_page=True)
            except:pass
            raise
        finally:
            (out/'results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
            print('Completion',report.get('complete',False),'Axe findings',len(report['axe']),report['errors'],flush=True)
            browser.close()
    if opt.axe:assert not report['axe'],report['axe'][:2]
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--url',default='http://127.0.0.1:4189/')
    a.add_argument('--out',default='.local/browser')
    a.add_argument('--width',type=int,default=1440)
    a.add_argument('--height',type=int,default=900)
    a.add_argument('--browser',choices=['edge','chromium','firefox'],default='chromium')
    a.add_argument('--fresh')
    a.add_argument('--axe',action='store_true')
    a.add_argument('--shots',action='store_true')
    main(a.parse_args())
