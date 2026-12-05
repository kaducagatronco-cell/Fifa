import random
from teams import PLAYERS, NATIONS, roster

def create(kind, nation, name='', role='ATA', player=None):
    player = player or roster(nation)[9]
    return dict(kind=kind,nation=nation,name=name or (NATIONS[nation] if kind=='manager' else PLAYERS[player]['name']),role=role,player=player,rating=60 if kind=='custom' else PLAYERS[player]['rating'],xp=0,played=0,wins=0,goals=0,season=1,points=0,budget=12000,energy=100,training=0,tactic=1,squad=roster(nation)[:11],history=[],offer=None,academy=0)

def train(c):
    if c['energy']<15:return 'Energia insuficiente'
    c['energy']-=15;c['training']+=1;c['xp']+=25
    if c['xp']>=100:c['rating']=min(99,c['rating']+1);c['xp']-=100
    return 'Treino concluído'

def finish(c, scored, conceded, personal_goals=0):
    c['played']+=1;c['wins']+=int(scored>conceded);c['goals']+=personal_goals
    c['points']+=3 if scored>conceded else int(scored==conceded)
    c['energy']=max(0,c['energy']-12);c['xp']+=20+personal_goals*15
    while c['xp']>=100:c['xp']-=100;c['rating']=min(99,c['rating']+1)
    c['budget']+=500+200*int(scored>conceded)-len(c['squad'])*20
    if c['played']%5==0:c['offer']=(c['nation']+random.randint(1,len(NATIONS)-1))%len(NATIONS)
    if c['played']%10==0:
        c['history'].append([c['season'],c['points']]);c['season']+=1;c['points']=0

def recruit(c):
    options=[k for k in PLAYERS if k not in c['squad'] and PLAYERS[k]['price']<=c['budget']]
    if not options:return 'Sem orçamento'
    k=max(options,key=lambda k:PLAYERS[k]['rating']); old=min(range(1,11),key=lambda i:PLAYERS[c['squad'][i]]['rating']);c['squad'][old]=k;c['budget']-=PLAYERS[k]['price'];return 'Contratado: '+PLAYERS[k]['name']
