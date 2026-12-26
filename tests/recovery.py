"""Browser checks for missing model assets, a slow connection and an interrupted demo response.
This test operates on the local demonstration and uses no real money.
"""
from pathlib import Path
import argparse,asyncio,json,hashlib,time,io
from playwright.async_api import async_playwright
ROOT=Path(__file__).resolve().parents[1]
def fixture():
    # A tiny solid-color BMP-free RGB PNG in memory for the minimum-dimension check.
    import struct,zlib
    def block(k,content):return struct.pack('>I',len(content))+k+content+struct.pack('>I',zlib.crc32(k+content))
    return (b'\x89PNG\r\n\x1a\n'+block(b'IHDR',struct.pack('>IIBBBBB',12,12,8,2,0,0,0))+
        block(b'IDAT',zlib.compress((b'\x00'+b'\x80\x70\x90'*12)*12))+block(b'IEND',b''))
async def suite(opts):
    target='http://127.0.0.1:'+str(opts.port)+'/'
    out=Path(opts.out)
    out.mkdir(exist_ok=True,parents=True)
    records={}
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(headless=True)
        for scenario in ['denied','slow','interrupted','no-db']:
            ctx=await browser.new_context(accept_downloads=True,reduced_motion='reduce',viewport={'width':1366,'height':768})
            p=await ctx.new_page()
            p.set_default_timeout(12000)
            errors=[];offsite=[];actions=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('request',lambda r:offsite.append(r.url[:70]) if r.url.startswith(('http:','https:')) and not r.url.startswith(target) else None)
            rec={'errors':errors,'offsite':offsite}
            records[scenario]=rec
            slow=asyncio.Event()
            if scenario=='denied':
                await p.route('**/*.onnx',lambda r:r.fulfill(status=503,body='Demo model unavailable'))
            if scenario=='slow':
                async def pause(r):
                    await slow.wait()
                    try:await r.continue_()
                    except Exception:pass
                await p.route('**/*.onnx',pause)
            if scenario=='interrupted':
                async def interrupted(r):
                    if r.request.method=='POST':
                        actions.append(r.request.post_data_json)
                        if len(actions)==1:
                            sent=await r.fetch()
                            assert sent.ok
                            await r.abort('failed')
                            return
                    await r.continue_()
                await p.route('**/api/demo',interrupted)
            if scenario=='no-db':
                await p.add_init_script("Object.defineProperty(window,'indexedDB',{get(){throw new Error('test storage off')}})")
                await p.route('**/api/demo',lambda r:r.fulfill(status=404,content_type='text/plain',body='Local static mode'))
            try:
                await p.goto(target,wait_until='load')
                await p.locator('header').wait_for()
                if scenario=='denied':
                    await p.locator('input[type=file]').set_input_files({'name':'small.png','mimeType':'image/png','buffer':fixture()})
                    await p.locator('.err').wait_for()
                    assert '40' in await p.locator('.err').inner_text()
                    await p.locator('.err button').click()
                    rec['min_dimension_check']=True
                t=time.perf_counter()
                await p.locator('.samples button').first.click()
                if scenario=='slow':
                    await p.locator('.loading .skip').wait_for()
                    rec['bypass_visible_s']=round(time.perf_counter()-t,2)
                    await p.locator('.loading .skip').click()
                await p.locator('.edit-fields').wait_for()
                if scenario in ('slow','denied'):
                    assert 'model was skipped or unavailable' in await p.locator('.edit-fields .notice').inner_text()
                    await p.screenshot(path=out/(scenario+'.png'),full_page=True)
                    rec['frame_ready']=True
                    slow.set()
                await p.locator('form .primary').click()
                await p.locator('.gift-side .primary').click()
                if scenario=='interrupted':
                    await p.locator('.gift-side [role=alert]').wait_for()
                    await p.locator('.gift-side .primary').click()
                    assert len(actions)==2 and actions[0]==actions[1]
                    rec['identical_retry']=True
                await p.locator('.save-actions .primary:enabled').wait_for()
                assert await p.locator('.receipt em').inner_text()=='RM 28.40'
                if scenario=='no-db':
                    await p.locator('.file-buttons .link').last.click()
                    await p.get_by_text('The album needs local storage.',exact=False).wait_for()
                    async with p.expect_download() as save:
                        await p.locator('.save-actions .primary').click()
                    dl=await save.value
                    rec['save_without_db']=not bool(await dl.failure())
                    assert rec['save_without_db']
                if scenario=='interrupted':
                    await p.locator('.desktop-nav button').nth(1).click()
                    await p.locator('dialog .receipt-row').first.wait_for()
                    rec['receipts']=await p.locator('dialog .receipt-row').count()
                    assert rec['receipts']==1
                assert not offsite and not errors
                rec['complete']=True
                print(scenario,rec,flush=True)
            except Exception as e:
                rec['error']=str(e)[:280]
                await p.screenshot(path=out/(scenario+'-failure.png'),full_page=True)
                raise
            finally:
                slow.set()
                (out/'results.json').write_text(json.dumps(records,indent=2))
                await ctx.close()
        await browser.close()
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--port',type=int,default=4189)
    a.add_argument('--out',default='.local/recovery')
    asyncio.run(suite(a.parse_args()))
