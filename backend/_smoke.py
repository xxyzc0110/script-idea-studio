import time, json, httpx
base='http://127.0.0.1:8010'
for _ in range(30):
    try:
        r=httpx.get(base+'/api/health',timeout=2); print('health', r.status_code, r.text); break
    except Exception as e:
        time.sleep(1)
else:
    raise SystemExit('server not up')
r=httpx.get(base+'/api/projects'); print('projects', r.status_code, [(p['id'],p['title']) for p in r.json()])
pid=r.json()[0]['id']
r=httpx.get(f'{base}/api/projects/{pid}/tree'); t=r.json(); print('chapters', len(t['chapters']), 'unassigned', len(t['unassigned_beats']))
r=httpx.post(f'{base}/api/projects/{pid}/predictions', json={'core_conflict':'循环谜案','constraints':'不要超自然解释','novelty':60,'count':3}); print('predict', r.status_code); pr=r.json(); print('engine',pr.get('engine'),'cands',[c['title'] for c in pr['candidates']])
r=httpx.post(f'{base}/api/predictions/{pr["id"]}/choose', json={'candidate_index':0}); print('choose', r.status_code, r.json()['beat']['title'])
r=httpx.post(f'{base}/api/projects/{pid}/characters/generate', json={'count':2}); print('chars', r.status_code, r.json().get('created'))
r=httpx.post(f'{base}/api/projects/{pid}/scenes/generate', json={'count':2}); print('scenes', r.status_code, r.json().get('created'))
r=httpx.post(f'{base}/api/projects/{pid}/props/generate', json={'count':2}); print('props', r.status_code, r.json().get('created'))
sc=httpx.get(f'{base}/api/projects/{pid}/scenes').json()[0]['id']
r=httpx.post(f'{base}/api/projects/{pid}/shots/generate', json={'scene_id':sc,'count':4}); print('shots', r.status_code, r.json().get('created'))
for path in ('export/project','export/settings','export/storyboard'):
    r=httpx.get(f'{base}/api/projects/{pid}/{path}'); print(path, r.status_code, r.headers.get('content-type'), len(r.content))
r=httpx.post(f'{base}/api/projects/{pid}/versions', json={'label':'v1'}); print('version', r.status_code, r.json())
