#!/usr/bin/env python3
"""Exit 0 if judge gateway has quota, 1 if rate-limited. Used by judge2_all.sh guard."""
import json,urllib.request,os
import json as _json
_g=_json.load(open('/home/kali/gateways/traeide2api/config.json'))
KEY=_g.get('api_key') or _g.get('key') or ''
try:
    req=urllib.request.Request('http://127.0.0.1:7867/v1/chat/completions',
        data=json.dumps({'model':'DeepSeek-V4.1-Flash','messages':[{'role':'user','content':'OK'}],'max_tokens':5}).encode(),
        headers={'Authorization':'Bearer '+KEY,'Content-Type':'application/json'})
    d=json.loads(urllib.request.urlopen(req,timeout=20).read())
    if 'error' in d: print('NO QUOTA:',str(d['error'])[:100]); raise SystemExit(1)
    print('QUOTA OK'); raise SystemExit(0)
except SystemExit: raise
except Exception as e:
    print('PROBE FAILED:',str(e)[:100]); raise SystemExit(1)
