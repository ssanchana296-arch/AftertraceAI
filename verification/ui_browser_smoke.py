import os, sys, tempfile, subprocess, time, json
from pathlib import Path
from urllib.request import urlopen, Request
from playwright.sync_api import sync_playwright

root=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    env={**os.environ,'DATABASE_URL':'sqlite:///'+str(tmp/'test.sqlite3'),'JWT_SECRET':'test-only-ui-secret-123456789123456789','STORAGE_DIR':str(tmp/'storage'),'PYTHONDONTWRITEBYTECODE':'1'}
    subprocess.run([sys.executable,'-c',"""from app.db.session import engine,SessionLocal
from app.db.base import Base
from app.services.bootstrap import bootstrap
Base.metadata.create_all(engine)
with SessionLocal() as db:
    bootstrap(db,'admin','test-password-1234'); db.commit()
"""],cwd=root,env=env,check=True)
    backend=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8012'],cwd=root,env=env,stdout=open(tmp/'backend.log','w'),stderr=subprocess.STDOUT)
    frontend=subprocess.Popen(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','5173','--strictPort'],cwd=root/'frontend',env=env,stdout=open(tmp/'frontend.log','w'),stderr=subprocess.STDOUT)
    try:
        for url in ('http://127.0.0.1:8012/health','http://127.0.0.1:5173/'):
            for i in range(360):
                try:
                    if urlopen(url,timeout=1).status==200:break
                except Exception:time.sleep(.25)
            else:raise RuntimeError(f'server unavailable: {url}')
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('AFTERTRACE_CHROMIUM_EXECUTABLE') or ('/tmp/chromium' if Path('/tmp/chromium').is_file() else None),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-zygote','--single-process'])
            context=browser.new_context(viewport={'width':1440,'height':900})
            denied=[]
            def route(r):
                if r.request.url.startswith(('http://127.0.0.1:5173/','http://127.0.0.1:8012/','data:','blob:')):r.continue_()
                else:denied.append(r.request.url);r.abort()
            context.route('**/*',route)
            page=context.new_page()
            errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
            page.on('dialog',lambda x:x.accept())
            page.set_default_timeout(30000)
            def screenshot(name):
                page.wait_for_timeout(450)
                page.screenshot(path=str(out/(name+'.png')),full_page=False)
                print('SCREENSHOT',name,flush=True)
            def nav(name):
                link=page.get_by_role('navigation',name='Main navigation').get_by_role('link',name=name,exact=True)
                if not link.is_visible(): page.locator('.secondary-nav summary').click()
                link.click()
            page.goto('http://127.0.0.1:5173/',wait_until='domcontentloaded')
            page.get_by_label('Username').wait_for()
            screenshot('01-login')
            page.get_by_label('Username').fill('admin');page.get_by_label('Password').fill('test-password-1234')
            page.get_by_role('button',name='Sign in').click()
            page.get_by_role('heading',name='Investigation overview').wait_for()
            page.get_by_text('No current correlation candidates. Connections above represent application navigation only.').wait_for()
            screenshot('02-empty-dashboard')
            page.get_by_role('button',name='Zoom in').click()
            assert page.get_by_test_id('graph-zoom').inner_text()=='118%'
            page.get_by_role('button',name='Reset visual layout').click()
            assert page.get_by_test_id('graph-zoom').inner_text()=='100%'
            page.get_by_role('button',name='Expand workspace').click()
            assert page.locator('.graph-expanded').count()==1
            page.keyboard.press('Escape')
            assert page.locator('.graph-expanded').count()==0
            print('PASS empty dashboard and graph controls',flush=True)
            nav('Dataset import')
            page.locator('input[type=file]').set_input_files({'name':'TEST-ONLY-missing.csv','mimeType':'text/csv','buffer':b'source_record_id,full_name,sex,age_min,age_max,district\nTEST-UI-M1,TEST ONLY Person A,female,20,25,Test District\nTEST-UI-M2,TEST ONLY Person B,male,30,36,Other District\n'})
            page.get_by_role('button',name='Discover columns').click()
            page.get_by_role('heading',name='Map 2 rows').wait_for()
            screenshot('03-import-preview')
            page.get_by_role('button',name='Save dataset').click()
            page.get_by_text('2 active records',exact=True).wait_for()
            screenshot('04-import-saved')
            page.get_by_role('button',name='Unidentified remains',exact=True).click()
            page.locator('input[type=file]').set_input_files({'name':'TEST-ONLY-remains.csv','mimeType':'text/csv','buffer':b'source_record_id,body_part_or_type,sex,estimated_age_min,estimated_age_max,district\nTEST-UI-U1,TEST ONLY remains A,female,21,27,Test District\nTEST-UI-U2,TEST ONLY remains B,male,31,37,Other District\n'})
            page.get_by_role('button',name='Discover columns').click()
            page.get_by_role('heading',name='Map 2 rows').wait_for()
            page.get_by_role('button',name='Save dataset').click()
            page.get_by_text('2 active records',exact=True).wait_for()
            print('PASS dataset preview and save, both case pools',flush=True)
            nav('Correlation lab')
            page.get_by_role('button',name='Run correlation').click()
            page.get_by_text('Engine status: completed',exact=False).wait_for(timeout=60000)
            page.locator('.candidate-sheet').first.wait_for()
            screenshot('05-correlation')
            page.get_by_role('button',name='Agreement and review').first.click()
            page.locator('.agreement-matrix table').wait_for()
            screenshot('06-agreement')
            nav('Overview')
            page.get_by_text('Forensic link analysis',exact=True).wait_for()
            page.locator('.record-inspector .hero-score').wait_for()
            screenshot('07-link-analysis')
            node=page.locator('.graph-node').first
            if node.count():
                node.click()
                screenshot('08-selected-inspector')
                box=node.bounding_box()
                if box:
                    page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
                    page.mouse.down();page.mouse.move(box['x']+box['width']/2+35,box['y']+box['height']/2+20,steps=8);page.mouse.up()
            page.get_by_role('button',name='Zoom in').click()
            assert page.get_by_test_id('graph-zoom').inner_text()=='118%'
            page.get_by_role('button',name='Fit to view').click()
            page.get_by_role('button',name='Reset visual layout').click()
            print('PASS populated graph, correlation, agreements, selection, drag, zoom, fit, reset',flush=True)
            nav('Case-Specific Investigation Assistant')
            page.get_by_label('Select case').locator('option',has_text='TEST-UI-M1').wait_for(state='attached')
            page.get_by_label('Select case').select_option(label='TEST-UI-M1 · TEST ONLY Person A')
            page.get_by_role('button',name='Summarize this case').click()
            page.get_by_role('button',name='Send',exact=True).click()
            page.get_by_text('TEST-UI-M1 — TEST ONLY Person A',exact=False).wait_for()
            screenshot('09-private-assistant')
            page.get_by_role('button',name='Show candidate matches').click()
            page.get_by_role('button',name='Send',exact=True).click()
            page.locator('.intel-result').wait_for()
            screenshot('10-private-candidates')
            nav('General Intelligence Assistant')
            page.get_by_role('button',name='List all missing persons',exact=True).click()
            page.get_by_role('button',name='Send',exact=True).click()
            page.get_by_text('2 matching records',exact=True).wait_for()
            screenshot('11-general-table')
            print('PASS both assistants, structured candidate and registry results',flush=True)
            nav('Person registry')
            page.get_by_text('TEST ONLY Person A',exact=True).wait_for()
            screenshot('12-person-registry')
            page.get_by_role('link',name='Open board').first.click()
            page.get_by_role('link',name='Ask About This Case').wait_for()
            screenshot('13-dossier')
            page.get_by_role('link',name='Ask About This Case').click()
            page.get_by_role('button',name='Summarize this case').wait_for()
            print('PASS case board direct assistant',flush=True)
            for label,name in [('Investigations','14-investigations'),('Cases relationships','15-relationships'),('DNA evidence','16-dna'),('Data quality','17-quality'),('Evidence','18-evidence'),('Investigation sightings','19-sightings'),('Public report review','20-tip-review'),('Reports','21-reports'),('Audit logs','22-audit'),('Settings','23-settings'),('Evaluation archive','24-evaluation'),('Global search','25-search'),('Users','26-users'),('Synthetic records','27-synthetic-disabled'),('Missing persons upload','28-missing-upload'),('Unidentified bodies upload','29-remains-upload'),('DNA upload','30-dna-upload')]:
                nav(label)
                page.wait_for_timeout(650)
                screenshot(name)
                assert page.locator('body').inner_text().strip(),label
            nav('Public tip submission')
            screenshot('31-public-tip')
            page.go_back(wait_until='domcontentloaded')
            nav('Overview')
            page.set_viewport_size({'width':1280,'height':800})
            page.get_by_role('heading',name='Investigation overview').wait_for()
            screenshot('32-laptop-dashboard')
            page.set_viewport_size({'width':390,'height':844})
            screenshot('33-mobile-dashboard')
            page.get_by_role('button',name='Toggle navigation').click()
            screenshot('34-mobile-navigation')
            nav('Case-Specific Investigation Assistant')
            page.get_by_label('Select case').wait_for()
            screenshot('35-mobile-case-assistant')
            assert not errors,errors
            assert not denied,denied
            print('PASS all major routes rendered; no uncaught page errors or external requests',flush=True)
            browser.close()
    finally:
        for proc in (frontend,backend):
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill()
        for f in ('backend.log','frontend.log'):
            if (tmp/f).exists(): print(f,(tmp/f).read_text()[-2500:])
