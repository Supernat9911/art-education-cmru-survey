"""Build with ACCEPTING=yes NOTICE=test before running. No external requests."""
from pathlib import Path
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
    submit = page.locator('form.survey button')
    submit.click()
    assert not sent
    for field in page.locator('fieldset').all():
        field.locator('label').nth(3).click()
    page.reload()
    assert page.locator('input[type=radio]:checked').count()==12
    submit.click()
    assert not sent
    page.locator('input[name=consent]').check()
    submit.click()
    page.get_by_text('ส่งอีกครั้ง',exact=True).wait_for()
    assert page.locator('input[type=radio]:checked').count()==12
    submit.click()
    page.get_by_text('บันทึกคำตอบแล้ว',exact=True).wait_for()
    assert len(sent)==2 and sent[0]==sent[1] and sent[0]['group']==group-1
    assert sum(k.startswith('PLO') for k in sent[0])==12
    page.close()

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium')
    for width in (360,1280):
        for group in (1,2,3):
            page=browser.new_page(viewport={'width':width,'height':800})
            page.set_default_timeout(3500)
            run(page,group)
            print('pass',width,group)
    browser.close()
