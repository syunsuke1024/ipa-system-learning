"""Release gate for *every* public 95-question bank, not just the original fixture.

Verifies entry-point labels, learning grading sizes, mock pagination sizes,
answer retention, and absence of intermediate mock scoring.
"""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'index.html').read_text(encoding='utf-8')
MANIFEST=json.loads((ROOT/'catalog/manifest.json').read_text(encoding='utf-8'))
SIZES={'A1':[10]*6,'A2':[8,8,7],'B':[4]*3}
MOCK_SIZES={'A1':[10]*6,'A2B':[8,8,7,4,4,4]}
STORAGE='ipa-system-unified-study-v1'
assert MANIFEST['banks'], 'At least one public 95 bank is required'

with sync_playwright() as pw:
    executable=os.environ.get('IPA_CHROMIUM_PATH') or ('/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None)
    browser=pw.chromium.launch(headless=True,executable_path=executable,args=['--no-sandbox','--disable-dev-shm-usage'])
    for entry in MANIFEST['banks']:
        bank=json.loads((ROOT/entry['file']).read_text(encoding='utf-8'))
        ver=bank['bank_version']
        assert len(bank['questions'])==95,ver
        assert {p:sum(q['section']==p for q in bank['questions']) for p in SIZES}=={'A1':60,'A2':23,'B':12},ver
        page=browser.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route('https://accounts.google.com/gsi/client',
          lambda route:route.fulfill(status=200,content_type='application/javascript',body=''))
        page.add_init_script('window.confirm=()=>{throw Error("native confirm banned")};window.alert=()=>{throw Error("native alert banned")};window.prompt=()=>{throw Error("native prompt banned")};')
        page.evaluate("""() => {const map={};Object.defineProperty(window,'localStorage',{configurable:true,value:{
          getItem:k=>map[k]??null,setItem:(k,v)=>{map[k]=String(v)},removeItem:k=>delete map[k]}})}""")
        page.set_content(HTML,wait_until='domcontentloaded')
        page.locator('button[data-view="library"]').first.click()
        page.locator('button[data-import-bank="1"]').click()
        page.locator('#bank-file').set_input_files(files=[{'name':'bank.json','mimeType':'application/json','buffer':json.dumps(bank,ensure_ascii=False).encode()}])
        assert page.locator('#modal').is_visible()
        page.locator('button[data-modal="yes"]').click()
        assert page.locator(f'button[data-mock-start="{ver}"]').count()==1
        assert '途中採点なし' in page.locator(f'button[data-mock-start="{ver}"]').inner_text()
        assert '10問ずつ採点' in page.locator(f'.library-bank button[data-bank="{ver}"][data-section="A1"]').inner_text()
        assert '8・8・7問' in page.locator(f'.library-bank button[data-bank="{ver}"][data-section="A2"]').inner_text()
        assert '4問ずつ採点' in page.locator(f'.library-bank button[data-bank="{ver}"][data-section="B"]').inner_text()
        total=0
        for part,groupSizes in SIZES.items():
            page.locator(f'button[data-bank="{ver}"][data-section="{part}"]').first.click()
            qs=[q for q in bank['questions'] if q['section']==part]
            pos=0
            for index,size in enumerate(groupSizes):
                assert page.locator('article.question').count()==size,(ver,part,index)
                assert page.locator('#submit-set').count()==1,(ver,part,index)
                assert page.locator('.explain').count()==0,(ver,part,index)
                assert f'第{index+1}/{len(groupSizes)}セット' in page.locator('main').inner_text()
                answers=[{'id':q['question_id'],'answer':q['answer']} for q in qs[pos:pos+size]]
                result=page.evaluate("""items=>{for(const q of items){
                  const e=[...document.querySelectorAll('article.question input[data-question]')].find(e=>e.dataset.question===q.id&&e.value===q.answer);
                  if(!e)return q.id;e.click();
                }return 'ok';}""",answers)
                assert result=='ok',(ver,part,index,result)
                assert page.locator('#submit-set').is_enabled()
                page.locator('#submit-set').click()
                assert page.locator('#modal').is_visible()
                page.locator('button[data-modal="yes"]').click()
                total+=size
                assert page.evaluate('window.__IPA_APP_STATUS__.records')==total,(ver,total)
                assert page.locator('.explain').count()==size
                pos+=size
                if index+1<len(groupSizes):
                    page.locator(f'button[data-study-block="{index+1}"]').first.click()
            assert pos==len(qs)
        data=json.loads(page.evaluate('localStorage.getItem("'+STORAGE+'")'))
        assert [a['total'] for a in data['attempts']]==[10]*6+[8,8,7]+[4]*3,(ver,data['attempts'])
        assert len(data['records'])==95 and len(data['attempts'])==12,ver
        assert all(a['mode']=='learning' for a in data['attempts'])
        # Simulate a fresh mock from the SAME newly added bank; no reset of stored learning grades.
        page.locator('button[data-view="library"]').first.click()
        page.locator(f'button[data-mock-start="{ver}"]').first.click()
        assert page.locator('#submit-set').count()==0
        for phase,sizes in MOCK_SIZES.items():
            if phase=='A2B':
                page.locator('button[data-mock-phase]').click()
                page.locator('button[data-modal="yes"]').click()
            for idx,size in enumerate(sizes):
                page.locator(f'button[data-mock-page="{idx}"]').first.click()
                assert page.locator('article.question').count()==size,(ver,phase,idx)
                assert page.locator('input[data-mock-answer]').count()==size*5
                assert page.locator('#submit-set').count()==0
                assert page.locator('.explain').count()==0
                assert page.evaluate('window.__IPA_APP_STATUS__.records')==95
            assert page.locator('button[data-mock-finalize]' if phase=='A2B' else 'button[data-mock-phase]').count()==1
        assert not errors,(ver,errors)
        print('PASS public full95 bank',ver,': 12 graded study batches and 12 ungraded mock screens')
        page.close()
    browser.close()
print('PASS all public 95q banks under current manifest:',len(MANIFEST['banks']))
