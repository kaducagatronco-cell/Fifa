from teams import PLAYERS, NATIONS
import random

def init(d):
    for k,v in dict(debt=0,loans={},xp={},league=[],round=0,club='Meu Clube',history=[],volume=100).items(): d.setdefault(k,v)

def action(d,k):
    init(d)
    if k=='bank':
        if d['debt']: return 'Quite a dívida primeiro'
        d['coins']+=1000; d['debt']=1100; return 'Crédito de 1000 FP; dívida 1100 FP'
    if k=='repay':
        n=min(d['coins'],d['debt']); d['coins']-=n; d['debt']-=n; return f'Pago: {n} FP'
    if k=='loan':
        options=[x for x in PLAYERS if x not in d['owned']]
        if not options or d['coins']<100:return 'Sem atletas disponíveis ou saldo'
        x=max(options,key=lambda x:PLAYERS[x]['rating']); d['coins']-=100; d['owned'].append(x); d['loans'][x]=3; return 'Emprestado: '+PLAYERS[x]['name']+' (3 partidas)'
    if k=='train':
        if d['coins']<50:return 'Saldo insuficiente'
        x=d['lineup'][9]; d['coins']-=50; d['xp'][x]=min(20,d['xp'].get(x,0)+1); return 'Treino: '+PLAYERS[x]['name']
    if k=='league':
        d['league']=random.sample([i for i in range(len(NATIONS)) if i!=d['team']],7); d['round']=0; d['history']=[]; return 'Liga criada: 7 rodadas'
    return ''

def finish(d,score):
    init(d)
    for x in list(d['loans']):
        d['loans'][x]-=1
        if d['loans'][x]<=0:
            del d['loans'][x]; d['owned'].remove(x)
            if x in d['lineup']:
                replacement=next((a for a in d['owned'] if a not in d['lineup']),None)
                if replacement:d['lineup'][d['lineup'].index(x)]=replacement
    if d['round']<len(d['league']):
        d['history'].append(list(score)); d['round']+=1
