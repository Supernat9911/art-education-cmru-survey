"""Build with ACCEPTING=yes NOTICE=test before running. No external requests."""
from pathlib import Path
import os
import json, zipfile, tempfile
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright

def run(page, group):
    sent = []
    def route_request(route):
        url = route.request.url
        assert url.startswith('https://survey.test/')
        path = url.removeprefix('https://survey.test/')
        if path == 'api/save':
            data = route.request.post_data_json
            sent.append(data)
            return route.fulfill(status=502 if len(sent)==1 else 200,json={'ok':len(sent)>1})
        route.fulfill(path=Path('dist') / (path if '.' in path else path+'.html'))
    page.route('**/*', route_request)
    page.goto(f'https://survey.test/{group}')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.get_by_text('ยังไม่ได้เลือกคะแนน',exact=True).count()==12
    submit = page.locator('form.survey button')
    submit.click()
    assert not sent
    for field in page.locator('fieldset').all():
        field.locator('label').nth(3).click()
    page.reload()
    assert page.locator('input[type=radio]:checked').count()==12
    assert page.get_by_text('✓ เลือกแล้ว: 4 คะแนน · เปลี่ยนได้',exact=True).count()==12
    first=page.locator('fieldset').first
    first.locator('label').nth(1).click()
    assert first.locator('.answer-status').inner_text()=='✓ เลือกแล้ว: 2 คะแนน · เปลี่ยนได้'
    assert first.locator('input:checked').count()==1
    first.locator('label').nth(3).click()
    submit.click()
    assert not sent
    page.locator('input[name=consent]').check()
    submit.click()
    page.get_by_text('ส่งอีกครั้ง',exact=True).wait_for()
    assert page.locator('input[type=radio]:checked').count()==12
    page.reload()
    page.locator('input[name=consent]').check()
    submit.click()
    page.get_by_text('บันทึกคำตอบแล้ว',exact=True).wait_for()
    assert len(sent)==2 and sent[0]==sent[1] and sent[0]['group']==group-1
    assert sum(k.startswith('PLO') for k in sent[0])==12
    page.close()

def report(page, width):
    groups=json.loads(Path('dist/data.js').read_text(encoding='utf-8').split('export const groups=')[1].split(';')[0])
    rows=[['2026-12-12T00:00:00Z',g,'yes',*([2,4]*6),'isolated test only'] for g in groups]
    def route_request(route):
        url=route.request.url
        if url=='https://accounts.google.com/gsi/client':
            return route.fulfill(content_type='application/javascript',body="window.google={accounts:{id:{initialize:({callback})=>callback({credential:'isolated-ui-test'}),renderButton:()=>{}}}}")
        assert url.startswith('https://survey.test/')
        path=url.removeprefix('https://survey.test/')
        if path=='api/client': return route.fulfill(json={'client':'isolated-ui-test'})
        if path=='api/admin': return route.fulfill(json={'ok':True,'rows':rows,'admin':'jaruwanpengsiri@gmail.com'})
        return route.fulfill(path=Path('dist')/(path if '.' in path else path+'.html'))
    page.route('**/*',route_request)
    page.goto('https://survey.test/login')
    page.get_by_text('ภาพรวม · 3 ชุด',exact=True).wait_for()
    assert page.locator('#admin-welcome').is_visible()
    assert page.locator('#admin-email').inner_text()=='jaruwanpengsiri@gmail.com'
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.locator('#report').inner_text().count('PNI Modified 1.000')==7
    page.locator('#group').select_option(groups[1])
    page.get_by_text('ภาพรวม · 1 ชุด',exact=True).wait_for()
    with page.expect_download() as download:
        page.locator('#excel').click()
    file=download.value
    assert file.suggested_filename.startswith('ArtEd-CMRU-survey-')
    with tempfile.TemporaryDirectory() as tmp:
        dest=Path(tmp)/'test.xlsx'
        file.save_as(dest)
        with zipfile.ZipFile(dest) as z:
            ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
            book=ET.fromstring(z.read('xl/workbook.xml'))
            assert [s.attrib['name'] for s in book.findall('s:sheets/s:sheet',ns)]==['Responses','PNI','Method']
            sheet=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
            assert len(sheet.findall('s:sheetData/s:row',ns))==2
    with page.expect_download() as download:
        page.locator('#csv').click()
    assert download.value.suggested_filename.endswith('.csv')
    page.close()
    print('pass dashboard, filtered Excel and CSV',width)

def persistent_login(browser):
    context=browser.new_context(viewport={'width':390,'height':844})
    client_loads=[]
    def route_request(route):
        url=route.request.url
        if url=='https://accounts.google.com/gsi/client':
            return route.fulfill(content_type='application/javascript',body="window.google={accounts:{id:{initialize:({callback})=>window.signIn=()=>callback({credential:'isolated-ui-test'}),renderButton:(el)=>{const b=document.createElement('button');b.textContent='Test Google sign in';b.onclick=window.signIn;el.append(b)}}}}")
        assert url.startswith('https://survey.test/')
        path=url.removeprefix('https://survey.test/')
        if path=='api/client':
            client_loads.append(True)
            return route.fulfill(json={'client':'isolated-ui-test'})
        if path=='api/admin':
            headers=route.request.all_headers()
            if headers.get('authorization')!='Bearer isolated-ui-test' and '__Host-arted_admin=local-test-session' not in headers.get('cookie',''):
                return route.fulfill(status=403,json={})
            return route.fulfill(json={'ok':True,'rows':[],'admin':'jaruwanpengsiri@gmail.com'},headers={'Set-Cookie':'__Host-arted_admin=local-test-session; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=2592000'})
        if path=='api/logout':
            return route.fulfill(json={'ok':True},headers={'Set-Cookie':'__Host-arted_admin=; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'})
        return route.fulfill(path=Path('dist')/(path if '.' in path else (path or 'index')+'.html'))
    context.route('**/*',route_request)
    page=context.new_page()
    page.goto('https://survey.test/login')
    page.get_by_role('button',name='Test Google sign in').click()
    page.locator('#admin-welcome').wait_for(state='visible')
    assert page.evaluate('document.cookie')==''
    page.close()
    page=context.new_page()
    page.goto('https://survey.test/login')
    page.locator('#admin-welcome').wait_for(state='visible')
    assert len(client_loads)==1
    page.locator('#logout').click()
    page.wait_for_url('https://survey.test/')
    assert not any(c['name']=='__Host-arted_admin' for c in context.cookies())
    page.goto('https://survey.test/login')
    page.get_by_role('button',name='Test Google sign in').wait_for()
    assert not page.locator('#admin-welcome').is_visible()
    assert len(client_loads)==2
    context.close()
    print('pass persistent login, reopen and logout (isolated browser)')

with sync_playwright() as p:
    browser=p.chromium.launch(**({'executable_path':os.environ['CHROMIUM_PATH']} if os.getenv('CHROMIUM_PATH') else {}))
    for width in (360,1280):
        for group in (1,2,3):
            page=browser.new_page(viewport={'width':width,'height':800})
            page.set_default_timeout(3500)
            run(page,group)
            print('pass',width,group)
        report(browser.new_page(viewport={'width':width,'height':800}),width)
    persistent_login(browser)
    browser.close()
