import json, os
from pathlib import Path
from teams import PLAYERS, roster
PATH=Path.home()/'.footballpro3d2026.json'
def load():
 try:
  d=json.loads(PATH.read_text()); assert isinstance(d['owned'],list); return d
 except (OSError,ValueError,KeyError,AssertionError,TypeError): return {'coins':3000,'owned':roster(0),'lineup':roster(0)[:11],'wins':0,'matches':0,'team':0,'formation':0}
def save(d):
 tmp=PATH.with_suffix('.tmp'); tmp.write_text(json.dumps(d)); os.replace(tmp,PATH)
def buy(d,k):
 if k in d['owned'] or d['coins']<PLAYERS[k]['price']:return False
 d['coins']-=PLAYERS[k]['price']; d['owned'].append(k); save(d); return True
def share(d):return ','.join(d['lineup'])
def receive(d,s):
 a=s.split(',');
 if len(a)!=11 or len(set(a))!=11 or not all(k in d['owned'] for k in a):return False
 d['lineup']=a; save(d); return True
