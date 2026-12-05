"""Persistent upgrade features; never overwrites previous save fields."""
from pathlib import Path
import json, sqlite3, time
from teams import PLAYERS
DB=Path.home()/'.footballpro_history.sqlite3'
DIFFICULTIES=['Iniciante','Amador','Semiprofissional','Profissional','Lendário','Ultimate']
def defaults(profile,settings):
    for k,v in dict(fps=60,deadzone=.12,style='Arcade',vibration=True,stadium=1,theme=0,narration=True,weather=0,zoom=1.,music_volume=.15,fx_volume=.35,voice_volume=.65).items():settings.setdefault(k,v)
    profile.setdefault('achievements',[])
    profile.setdefault('match_log',[])
    profile.setdefault('club_color',0)
def record(profile,context,teams,score,shots,passes):
    item=dict(date=time.strftime('%Y-%m-%d %H:%M'),context=context,teams=teams,score=list(score),shots=list(shots),passes=list(passes))
    profile['match_log'].append(item);profile['match_log']=profile['match_log'][-100:]
    for name,condition in [('Primeira partida',profile['matches']>=1),('Primeira vitória',profile['wins']>=1),('Dez vitórias',profile['wins']>=10)]:
        if condition and name not in profile['achievements']:profile['achievements'].append(name)
    try:
        with sqlite3.connect(DB) as db:
            db.execute('CREATE TABLE IF NOT EXISTS matches (id INTEGER PRIMARY KEY, date TEXT, payload TEXT)')
            db.execute('INSERT INTO matches(date,payload) VALUES (?,?)',(item['date'],json.dumps(item,ensure_ascii=False)))
    except sqlite3.Error:pass
