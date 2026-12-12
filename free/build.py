import ast, json, os, shutil, subprocess
from pathlib import Path
import jinja2, qrcode
os.chdir(Path(__file__).parent)
out=Path('dist')
out.mkdir(exist_ok=True)
shutil.copytree('../static',out/'static',dirs_exist_ok=True)
data={}
for n in ast.parse(Path('../app.py').read_text(encoding='utf-8')).body:
    if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('groups','group_desc','group_basis','items','scale','prompts'):
        data[n.targets[0].id]=ast.literal_eval(n.value)
data['keys']=[f'PLO{i}_{k}' for i in range(1,7) for k in 'DI']
(out/'data.js').write_text(''.join(f'export const {k}={json.dumps(v,ensure_ascii=False)};\n' for k,v in data.items()),encoding='utf-8')
env=jinja2.Environment(loader=jinja2.FileSystemLoader('../templates'),autoescape=True)
url=os.getenv('PUBLIC_URL','https://artedu-cmru.pages.dev').rstrip('/')
notice=os.getenv('NOTICE','').strip()
ready=bool(notice and os.getenv('ACCEPTING')=='yes')
logo=None
if Path('../static/logo.png').exists():
    from PIL import Image
    with Image.open('../static/logo.png') as im: logo=dict(w=im.width,h=im.height,canva=True)
    shutil.copy('../static/logo.png',out/'logo.png')
for i in range(4):
    path='/'+(str(i) if i else '')
    qrcode.make(url+path).save(out/('qr'+(str(i) if i else '')+'.png'))
    page=env.get_template('index.html').render(**data,g=i-1 if i else None,values={},ready=ready,notice=notice,url=url,logo=logo)
    for j in range(3):page=page.replace('/survey/'+str(j),'/'+str(j+1))
    if i:
        page=page.replace('<form method="post"',f'<form data-group="{i-1}" method="post"').replace('name="csrf"','name="unused"')
    else:
        page=page.replace('</details>',''.join(f'<p><a href="/qr{j}.png" download>QR · {name}</a></p>' for j,name in enumerate(data['groups'],1))+'</details>')
    (out/f'{i or "index"}.html').write_text(page,encoding='utf-8')
shutil.copy('form.js',out/'static/form.js')
(out/'login.html').write_text(env.from_string(Path('admin.html').read_text(encoding='utf-8')).render(ready=True,logo=logo,is_admin=False),encoding='utf-8')
(out/'_headers').write_text('/*\n  X-Content-Type-Options: nosniff\n  X-Frame-Options: DENY\n  Referrer-Policy: strict-origin-when-cross-origin\n  Content-Security-Policy: frame-ancestors none; base-uri none; form-action none\n',encoding='utf-8')
(out/'404.html').write_text('<meta charset=utf-8><a href="/">กลับหน้าหลัก</a>',encoding='utf-8')
for src,dest in [('worker.js','_worker.js'),('admin.js','admin.js')]:
    subprocess.run(['node','--input-type=module','-e',"import {build} from 'esbuild'; await build({entryPoints:[process.argv[1]],format:'esm',bundle:true,minify:true,outfile:process.argv[2]})",src,'dist/'+dest],check=True)
