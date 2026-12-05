"""Football Pro 3D — interface Ursina, Windows."""
import os, sys, random
from gamepad import Gamepad
from match_clock import FixedClock
import upgrade
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
from ursina import *
from teams import NATIONS, PLAYERS, roster
from player_profile import load,save,buy,share,receive
import career, extras
from simulation import Match
from arena import Arena
from sound import Sounds
from network import LAN,local_ip

profile=load();extras.init(profile)
settings=profile.setdefault('settings3d',{'resolution':[1280,720],'fullscreen':False,'quality':1,'duration':180,'difficulty':1,'camera':0,'music':True,'fx':True})
upgrade.defaults(profile,settings)
# Hotfix 1: initialize the window once, without redundant resize events.
app=Ursina(title='Football Pro 3D | V1.0 Preview - Hotfix 1',size=tuple(settings['resolution']),fullscreen=bool(settings['fullscreen']),borderless=False,development_mode=False,vsync=False)
window.color=color.rgb(12,24,38)

# The game uses a centered UI root, not individually screen-anchored controls.
# Replace the engine's resize listener, which may touch removed NodePaths.
def fit_game_ui(aspect):
    root=globals().get('ui')
    if root is not None and not root.is_empty():
        root.scale=min(1.0, aspect / 1.1)

def safe_window_resize():
    w,h=app.win.getSize()
    if w<=0 or h<=0:
        return  # minimized or not yet initialized
    aspect=w/h
    camera.set_shader_input('window_size', [int(w),int(h)])
    camera.ui_lens.set_film_size(camera._ui_size * aspect / 2, camera._ui_size / 2)
    if camera.orthographic:
        camera.orthographic_lens.set_film_size(camera.fov * aspect,camera.fov)
        app.cam.node().set_lens(camera.orthographic_lens)
    fit_game_ui(aspect)

app.ignore('aspectRatioChanged')
app.accept('aspectRatioChanged',safe_window_resize)
safe_window_resize()
ui=Entity(parent=camera.ui); arena=Arena(); pad=Gamepad(); fixed_clock=FixedClock(); pad_data={}; menu_focus=0; focus_index=0; sounds=Sounds(ROOT);sounds.music_enabled=settings['music'];sounds.enabled=settings['fx'];sounds.next()
page='';status=''; nation=int(profile.get('team',0)); opponent=(nation+1)%len(NATIONS); match=None; lan=None; mode='solo'; context='friendly'; paused=False; recorded=False; side=0; selection=0; market_index=0; market_filter=0; career_kind='existing'; club_slot=0; ipfield=None; last_hud=''; hud=None; notice=None; cam=settings['camera']; buttons=[]; switch_flag=False; league_active=False; use_custom=False

def clear(name):
    global ui,page,buttons,focus_index
    for child in list(ui.children):destroy(child)
    page=name;buttons=[];focus_index=0
    fit_game_ui(window.aspect_ratio)
    if name!='game':arena.root.enabled=False
    if name!='game':
        Entity(parent=ui,model='quad',scale=(max(2,window.aspect_ratio),1),texture='assets/menu_background.png',z=2)
        Entity(parent=ui,model='quad',position=(0,.405,1.8),scale=(.94,.16),color=color.rgba(7,19,27,175))

def label(s,x=0,y=0,scale=1,**kw):return Text(parent=ui,text=str(s),position=(x,y),origin=(0,0),scale=scale,**kw)
def btn(s,x,y,action,w=.32,h=.055):
    b=Button(parent=ui,text='',position=(x,y,-.05),scale=(w,h),color=color.rgba(21,41,48,245),highlight_color=color.rgb(29,92,74),pressed_color=color.rgb(21,122,85))
    # Independent label avoids inherited nonuniform button scale.
    label(s,x,y,min(.95,w/max(.10,len(s)*.009)),color=color.rgb(238,247,244),z=-.08)
    def call():sounds.play('click');action()
    b.on_click=call;buttons.append(b);return b

def header(title,sub=''):
    label('FOOTBALL PRO   /   MEGA UPDATE',0,.455,.85,color=color.rgb(75,245,165));label(title,0,.375,1.55);label(sub,0,.305,.83,color=color.light_gray)
def back(action):btn('Voltar',0,-.43,action,.24)
def persist():profile['team']=nation;save(profile)
def menu(msg=''):
    clear('menu');header('Central de futebol',f"{profile['club']}  |  {profile['coins']} FP  |  {profile['wins']} vitórias")
    items=[('Partida rápida',lambda:teams('friendly')),('Meu Time',club),('Carreiras',careers),('Liga / Copa',competitions),('Multiplayer LAN',lan_menu),('Configurações',options),('Como jogar',help_menu),('Sair',application.quit)]
    for i,(s,f) in enumerate(items):btn(s,(-.18,.18)[i%2],.21-(i//2)*.115,f,.32,.075)
    label(msg,0,-.31,.8,color=color.azure);btn('Histórico e conquistas',0,-.375,history_menu,.48,.055)

def history_menu():
    clear('history');header('Histórico e conquistas','Últimas partidas salvas localmente')
    for i,r in enumerate(profile['match_log'][-5:][::-1]):
        label(f"{r['teams'][0]} {r['score'][0]} x {r['score'][1]} {r['teams'][1]}",0,.23-i*.055,.85)
    label('Conquistas: '+(', '.join(profile['achievements']) or 'Nenhuma ainda'),0,-.12,.75)
    back(menu)

def teams(kind='friendly',msg=''):
    global context
    context=kind;clear('teams');header('Escolha das seleções',msg or '48 seleções • elencos fictícios')
    label(NATIONS[nation],-.19,.17,1.25);label(NATIONS[opponent],.19,.17,1.25)
    btn('<',-.31,.08,lambda:change_team(0,-1),.10);btn('>',-.07,.08,lambda:change_team(0,1),.10)
    btn('<',.07,.08,lambda:change_team(1,-1),.10);btn('>',.31,.08,lambda:change_team(1,1),.10)
    btn('Jogar partida',0,-.08,lambda:start('solo',kind),.52,.08);back(menu if kind=='friendly' else club)
def change_team(t,d):
    global nation,opponent
    if t==0:nation=(nation+d)%len(NATIONS);persist()
    else:opponent=(opponent+d)%len(NATIONS)
    teams(context)

def club(msg=''):
    clear('club');header('Meu Time Ultimate',f"{profile['club']}  |  Saldo: {profile['coins']} FP  |  Dívida: {profile['debt']} FP")
    items=[('Escalação',lineup),('Mercado',market),('Banco / empréstimos',bank),('Compartilhar elenco',sharing),('Personalizar clube',customize),('Treinar atacante',lambda:club(extra('train'))),('Jogar Meu Time',lambda:teams('club')),('Estatísticas',stats)]
    for i,(s,f) in enumerate(items):btn(s,(-.19,.19)[i%2],.21-i//2*.115,f,.35,.075)
    label(msg,0,-.29,.75,color=color.azure);back(menu)
def extra(k):r=extras.action(profile,k);persist();return r

def bank(msg=''):
    clear('bank');header('Banco e contratos',f"Saldo {profile['coins']} FP • Dívida {profile['debt']} FP • {len(profile['loans'])} empréstimos")
    btn('Crédito: +1000 FP / dívida 1100',0,.16,lambda:bank(extra('bank')),.64)
    btn('Pagar dívida',0,.075,lambda:bank(extra('repay')),.64)
    btn('Emprestar atleta por 3 jogos (100 FP)',0,-.01,lambda:bank(extra('loan')),.64)
    label(msg,0,-.13,.77,color=color.azure)
    for i,(k,v) in enumerate(list(profile['loans'].items())[:3]):label(f"{PLAYERS[k]['name']} — {v} jogos",0,-.19-i*.035,.75)
    back(club)

def market(msg=''):
    clear('market');header('Mercado de jogadores',f"{profile['coins']} FP • {len(profile['owned'])} atletas próprios/emprestados")
    ids=roster(market_filter);k=ids[market_index%len(ids)];p=PLAYERS[k]
    label(f"{p['name']} | {p['role']} | GER {p['rating']} | {p['price']} FP",0,.18,.95)
    btn('< seleção',-.22,.09,lambda:market_move(-1,0),.25);btn('seleção >',.22,.09,lambda:market_move(1,0),.25)
    btn('< atleta',-.22,.01,lambda:market_move(0,-1),.25);btn('atleta >',.22,.01,lambda:market_move(0,1),.25)
    btn('Comprar',-.18,-.09,lambda:market('Comprado' if buy(profile,k) else 'Saldo insuficiente ou atleta já adquirido'),.27)
    btn('Vender',.18,-.09,lambda:sell(k),.27);label(msg,0,-.21,.8,color=color.azure);back(club)
def market_move(t,i):
    global market_filter,market_index
    market_filter=(market_filter+t)%len(NATIONS);market_index=(market_index+i)%18;market()
def sell(k):
    if k not in profile['owned'] or k in profile['lineup'] or k in profile['loans']:return market('Não pode vender atleta titular, emprestado ou não adquirido')
    profile['owned'].remove(k);profile['coins']+=PLAYERS[k]['price']//2;persist();market('Atleta vendido')

def lineup(msg=''):
    clear('lineup');header('Mapa de escalação',f"Formação: {['4-3-3','4-2-3-1','3-5-2'][profile['formation']%3]} • escolha uma posição")
    Entity(parent=ui,model='quad',position=(-.17,-.015,1),scale=(.38,.49),color=color.rgb(30,105,61))
    coords=[(0,-.21),(-.13,-.11),(-.04,-.11),(.04,-.11),(.13,-.11),(-.11,.02),(0,.02),(.11,.02),(-.12,.15),(0,.15),(.12,.15)]
    for i,(x,y) in enumerate(coords):
        k=profile['lineup'][i];b=btn(str(PLAYERS[k]['rating']),x-.17,y-.015,lambda i=i:lineup_slot(i),.073,.046)
        if i==club_slot:b.color=color.azure
    label(PLAYERS[profile['lineup'][club_slot]]['name'],.23,.19,.72)
    btn('Trocar atleta',.23,.10,replace_player,.27);btn('Formação +',.23,.02,formation,.27)
    label(msg,.23,-.09,.65);back(club)
def lineup_slot(i):
    global club_slot
    club_slot=i;lineup()
def replace_player():
    candidates=[k for k in profile['owned'] if k not in profile['lineup'] and (club_slot!=0 or PLAYERS[k]['role']=='GOL')]
    if not candidates:return lineup('Sem reserva disponível')
    profile['lineup'][club_slot]=candidates[0];persist();lineup('Escalação salva')
def formation():profile['formation']=(profile['formation']+1)%3;persist();lineup()

def sharing(msg=''):
    clear('sharing');header('Compartilhar elenco','Só é possível importar atletas que você já possui.')
    label('Seu código:',0,.19);f=InputField(parent=ui,default_value=share(profile),position=(0,.12),scale=(.70,.06));f.text=share(profile)
    btn('Importar código digitado',0,-.02,lambda:sharing('Importado' if receive(profile,f.text.strip()) else 'Código inválido ou atletas ausentes'),.55)
    label(msg,0,-.14,.8);back(club)
def customize():
    clear('customize');header('Personalizar clube','Nome salvo no perfil local')
    f=InputField(parent=ui,default_value=profile['club'],position=(0,.13),scale=(.55,.06));f.text=profile['club']
    def commit():profile['club']=f.text.strip()[:28] or 'Meu Clube';persist();club('Nome salvo')
    btn('Salvar',0,-.01,commit);back(club)
def stats():
    clear('stats');header('Estatísticas',f"Partidas: {profile['matches']} • Vitórias: {profile['wins']}")
    label(f"Atletas: {len(profile['owned'])}\nSaldo: {profile['coins']} FP\nDívida: {profile['debt']} FP\nTreinos: {sum(profile['xp'].values())}",0,.06,1.25);back(club)

def careers():
    clear('careers');header('Três carreiras','Jogue, treine e desenvolva seu atleta ou equipe')
    for i,(s,k) in enumerate([('Jogador existente','existing'),('Criar meu jogador','custom'),('Manager','manager')]):btn(s,0,.21-i*.10,lambda k=k:career_create(k),.54,.07)
    if profile.get('career'):btn('Continuar carreira salva',0,-.13,career_panel,.54,.07)
    back(menu)
def career_create(k):
    clear('career_create');header('Nova carreira',NATIONS[nation]);label('Seleção atual: '+NATIONS[nation],0,.20)
    f=InputField(parent=ui,default_value='Meu Atleta',position=(0,.10),scale=(.50,.06)) if k=='custom' else None
    def commit(role):
        index={'DEF':2,'MEI':6,'ATA':9}[role];profile['career']=career.create(k,nation,f.text.strip()[:25] if f else '',role,roster(nation)[index]);persist();career_panel()
    for i,r in enumerate(('DEF','MEI','ATA')):btn(r,(i-1)*.19,-.02,lambda r=r:commit(r),.16)
    back(careers)
def career_panel(msg=''):
    c=profile['career'];clear('career');header(c['name'],f"Temporada {c['season']} • GER {c['rating']} • XP {c['xp']} • Energia {c['energy']}")
    label(f"Jogos {c['played']} | Vitórias {c['wins']} | Gols {c['goals']} | Pontos {c['points']} | Orçamento {c['budget']}",0,.22,.82)
    items=[('Jogar próxima partida',career_game),('Treinar',lambda:career_do('train')),('Descansar',lambda:career_do('rest'))]
    if c['kind']=='manager':items += [('Contratar',lambda:career_do('recruit')),('Tática +',lambda:career_do('tactic')),('Academia (500 FP)',lambda:career_do('academy'))]
    if c.get('offer') is not None:items.append(('Aceitar transferência',lambda:career_do('offer')))
    for i,(s,f) in enumerate(items):btn(s,(-.19,.19)[i%2],.13-i//2*.082,f,.35)
    label(msg,0,-.29,.75,color=color.azure);back(careers)
def career_do(k):
    c=profile['career'];msg='Salvo'
    if k=='train':msg=career.train(c)
    elif k=='rest':c['energy']=min(100,c['energy']+35)
    elif k=='recruit':msg=career.recruit(c)
    elif k=='tactic':c['tactic']=(c['tactic']+1)%3
    elif k=='academy':
        if c['budget']>=500:c['budget']-=500;c['academy']+=1
        else:msg='Orçamento insuficiente'
    elif k=='offer' and c.get('offer') is not None:c['nation']=c['offer'];c['offer']=None
    persist();career_panel(msg)
def career_game():
    global nation,opponent
    nation=profile['career']['nation'];opponent=(nation+random.randint(1,len(NATIONS)-1))%len(NATIONS);start('solo','career')

def competitions(msg=''):
    clear('competitions');header('Competições','Liga de 7 rodadas e copa eliminatória simplificada')
    label(f"Rodada {profile['round']}/{len(profile['league'])} • {sum(3 if a>b else int(a==b) for a,b in profile['history'])} pontos",0,.2)
    btn('Nova liga',0,.10,lambda:competitions(extra('league')),.5);btn('Próxima rodada',0,.01,league_game,.5)
    btn('Nova copa (5 fases)',0,-.08,new_cup,.5);btn('Jogar fase da copa',0,-.17,cup_game,.5)
    label(msg,0,-.30,.75,color=color.azure);back(menu)
def league_game():
    global opponent
    if profile['round']>=len(profile['league']):return competitions('Crie uma nova liga')
    opponent=profile['league'][profile['round']];start('solo','league')
def new_cup():profile['cup']={'round':0,'active':True,'opponents':random.sample([i for i in range(len(NATIONS)) if i!=nation],5)};persist();competitions('Copa iniciada')
def cup_game():
    global opponent
    c=profile.get('cup',{});
    if not c.get('active'):return competitions('Crie uma nova copa')
    opponent=c['opponents'][c['round']];start('solo','cup')

def lan_menu(msg=''):
    clear('lan');header('Multiplayer LAN',f"Seu IP: {local_ip()} • UDP 27842 • {NATIONS[nation]}")
    f=InputField(parent=ui,default_value='127.0.0.1',position=(0,.12),scale=(.55,.06));f.text='127.0.0.1'
    btn('Criar sala',0,.02,lambda:start('host','friendly'),.55);btn('Entrar pelo IP',0,-.065,lambda:start('client','friendly',f.text.strip()),.55)
    btn('Trocar seleção',0,-.15,lan_change,.55);label(msg,0,-.27,.75,color=color.azure);back(menu)
def lan_change():
    global nation
    nation=(nation+1)%len(NATIONS);persist();lan_menu()

def options():
    clear('options');header('Configurações','Resolução da janela • TV e monitor • interface centralizada')
    sizes=[(1024,768),(1280,720),(1366,768),(1920,1080),(2560,1440),(3440,1440),(3840,2160)]
    for i,(w,h) in enumerate(sizes):btn(f'{w} × {h}',(-.23,0,.23)[i%3],.22-i//3*.066,lambda w=w,h=h:resolution(w,h),.21,.052)
    btn('Tela cheia: '+('SIM' if window.fullscreen else 'NÃO'),-.19,-.04,toggle_full,.35)
    btn('Detalhes: '+('ALTO' if settings['quality'] else 'BAIXO'),.19,-.04,lambda:setting('quality',1-settings['quality']),.35)
    btn('Duração: '+str(settings['duration']//60)+' min',-.19,-.12,lambda:setting('duration',{180:300,300:600,600:180}[settings['duration']]),.35)
    btn('IA: '+upgrade.DIFFICULTIES[settings['difficulty']%6],.19,-.12,lambda:setting('difficulty',(settings['difficulty']+1)%6),.35)
    btn('Música: '+('ON' if sounds.music_enabled else 'OFF'),-.19,-.20,toggle_music,.35)
    btn('Efeitos: '+('ON' if sounds.enabled else 'OFF'),.19,-.20,toggle_fx,.35)
    btn('Próxima música',-.19,-.28,sounds.next,.35);btn('Avançado',.19,-.28,advanced_options,.35);back(menu)
def advanced_options():
    clear('advanced');header('Desempenho e jogabilidade','Preferências salvas')
    def change(k,v):
        settings[k]=v
        if k=='fps':_clock.set_frame_rate(v)
        persist();advanced_options()
    rows=[('FPS: '+str(settings['fps']),lambda:change('fps',[30,60,90,120,144,240][([30,60,90,120,144,240].index(settings['fps'])+1)%6])),('Estilo: '+settings['style'],lambda:change('style','Simulação' if settings['style']=='Arcade' else 'Arcade')),('Zona morta: '+str(round(settings['deadzone']*100))+'%',lambda:change('deadzone',.10 if settings['deadzone']>=.30 else round(settings['deadzone']+.05,2))),('Vibração: '+str(settings['vibration']),lambda:change('vibration',not settings['vibration'])),('Estádio: '+str(settings['stadium']+1),lambda:change('stadium',(settings['stadium']+1)%3)),('Gramado: '+['Seco','Molhado'][settings['weather']],lambda:change('weather',1-settings['weather'])),('Narração: '+str(settings['narration']),lambda:change('narration',not settings['narration'])),('Zoom: '+str(settings['zoom']),lambda:change('zoom',1.0 if settings['zoom']>=1.4 else round(settings['zoom']+.1,1)))]
    for i,(text,action) in enumerate(rows):btn(text,(-.21,.21)[i%2],.21-i//2*.1,action,.39,.075)
    back(options)

def setting(k,v):settings[k]=v;persist();options()
def resolution(w,h):
    window.fullscreen=False;window.size=Vec2(w,h);window.center_on_screen();settings['resolution']=[w,h];settings['fullscreen']=False;persist();options()
def toggle_full():window.fullscreen=not window.fullscreen;settings['fullscreen']=window.fullscreen;persist();options()
def toggle_music():sounds.toggle();settings['music']=sounds.music_enabled;persist();options()
def toggle_fx():sounds.enabled=not sounds.enabled;settings['fx']=sounds.enabled;persist();options()
def help_menu():
    clear('help');header('Como jogar','Mouse nos menus • teclado durante a partida')
    label('WASD / setas: mover     Shift: correr\nJ: passe     K: chute     L: passe aéreo\nE: desarme     Q: trocar jogador\nC: câmera     Esc: pausar / sair\nF11: tela cheia\nLAN: mesma rede, seleções diferentes, porta UDP 27842',0,.02,1.05);back(menu)

def start(m,kind,ip=''):
    global match,mode,context,lan,paused,recorded,side,cam,hud,notice,last_hud,switch_flag
    if nation==opponent and m=='solo':return teams(kind,'Escolha seleções diferentes') if kind in ('friendly','club') else menu('Seleções iguais')
    if lan:lan.close();lan=None
    mode=m;context=kind;side=int(m=='client');paused=False;recorded=False;switch_flag=False;cam=settings['camera'];last_hud=''
    fixed=None;form=profile['formation'] if kind=='club' else 0
    if kind=='career':
        c=profile['career'];fixed={'DEF':2,'MEI':6,'ATA':9}.get(c['role'],9) if c['kind']!='manager' else None;form=c['tactic'] if c['kind']=='manager' else 0
    ids=profile['lineup'] if kind=='club' else profile['career']['squad'] if kind=='career' else roster(nation)[:11]
    ratings=[[min(99,PLAYERS[k]['rating']+profile['xp'].get(k,0)) for k in ids],[PLAYERS[k]['rating'] for k in roster(opponent)[:11]]]
    if fixed is not None:ratings[0][fixed]=profile['career']['rating']
    match=Match(settings['duration'],settings['difficulty'],fixed,form,ratings);match.style=settings['style'];match.wet=bool(settings['weather']);fixed_clock.acc=0
    if m!='solo':
        try:lan=LAN(m,nation,ip)
        except OSError as e:return lan_menu(str(e)[:90])
    clear('game');arena.setup(nation,opponent);arena.root.enabled=True;arena.configure(settings['stadium']);arena.detail.enabled=bool(settings['quality']);camera.fov=75/settings['zoom']
    hud=label('',0,.445,1.1);notice=label('',0,.39,.78,color=color.azure)
    label('WASD mover | J passe | K chute | L alto | E desarme | Q troca | C câmera',0,-.455,.8)
    btn('Pausa / sair',.31,-.36,pause,.20,.05);btn('Câmera',-.31,-.36,change_camera,.17,.05)
    sounds.play('start');sounds.next();arena.draw(match,.016,cam,side)
def change_camera():
    global cam
    cam=(cam+1)%3;settings['camera']=cam;persist()
def pause():
    global paused
    if mode!='solo':leave();return
    paused=not paused
    if paused:notice.text='PAUSADO — Esc para voltar | M para menu'
    else:notice.text=''
def leave():
    global lan,match
    if lan:lan.close();lan=None
    match=None;menu()
def finish():
    global recorded,lan
    if recorded:return
    recorded=True;sounds.play('end');s=match.score if side==0 else match.score[::-1];profile['matches']+=1;profile['wins']+=int(s[0]>s[1]);profile['coins']+=120+int(s[0]>s[1])*180
    upgrade.record(profile,context,[NATIONS[nation],NATIONS[lan.remote_team if lan and lan.remote_team is not None else opponent]],s,match.shots,match.passes)
    # Preserve league progress outside unrelated matches.
    league=profile['league'];round0=profile['round'];history=profile['history'].copy();extras.finish(profile,s)
    if context!='league':profile['league']=league;profile['round']=round0;profile['history']=history
    if context=='career':career.finish(profile['career'],*s,personal_goals=match.goals)
    if context=='cup':
        c=profile['cup'];c['round']+=int(s[0]>s[1]);c['active']=s[0]>s[1] and c['round']<5
    persist()
    if lan:
        if mode=='host':
            for _ in range(3):lan.send(dict(kind='state',team=nation,state=match.snapshot()))
        lan.close();lan=None
    clear('result');header('Fim de jogo',f'{NATIONS[nation]}  {s[0]} × {s[1]}  adversário')
    label(f"Chutes: {match.shots[side]}  |  Passes: {match.passes[side]}\nSaldo: {profile['coins']} FP",0,.10,1.1)
    btn('Continuar',0,-.1,career_panel if context=='career' else competitions if context in ('league','cup') else menu,.45)

def control():
    global switch_flag
    c=dict(x=int(bool(held_keys['d'] or held_keys['right arrow']))-int(bool(held_keys['a'] or held_keys['left arrow'])),z=int(bool(held_keys['w'] or held_keys['up arrow']))-int(bool(held_keys['s'] or held_keys['down arrow'])),run=bool(held_keys['shift']),shot=bool(held_keys['k']),**{'pass':bool(held_keys['j'])},lob=bool(held_keys['l']),tackle=bool(held_keys['e']),switch=switch_flag or (mode=='client' and bool(held_keys['q'])));switch_flag=False
    c.update(through=bool(held_keys['i']),placed=bool(held_keys['r']),protect=bool(held_keys['control']))
    if pad_data:
        if abs(pad_data.get('x',0))+abs(pad_data.get('z',0))>0:c['x']=pad_data['x'];c['z']=pad_data['z']
        for k in ('run','shot','pass','lob','tackle','through','placed','protect'):c[k]=c[k] or pad_data.get(k,False)
    return c

def update():
    global last_hud,opponent,pad_data,switch_flag,focus_index
    pad_data,edges=pad.poll(settings['deadzone'])
    if page!='game' and buttons:
        if edges.intersection({'down','right'}):focus_index=(focus_index+1)%len(buttons)
        if edges.intersection({'up','left'}):focus_index=(focus_index-1)%len(buttons)
        if edges.intersection({'up','left','down','right'}):
            for i,b in enumerate(buttons):b.color=color.rgb(30,100,75) if i==focus_index else color.rgb(21,41,48)
        if 'pass' in edges:buttons[focus_index].on_click();return
    if page=='game':
        if 'switch' in edges:switch_flag=True
        if 'pause' in edges:pause();return
        if 'camera' in edges:change_camera()
    if page!='game' or not match or paused:return
    dt=min(time.dt,.15);c=control()
    if lan:
        if not lan.tick(match,c):
            msg=lan.status;leave();lan_menu(msg);return
        if lan.remote_team is not None:
            a,b=(nation,lan.remote_team) if side==0 else (lan.remote_team,nation);arena.setup(a,b)
        if lan.status!='Conectado':notice.text=lan.status;return
        if mode=='host':
            def tick(h):
                match.step(h,[c,lan.remote]);c['switch']=False;lan.remote['switch']=False
            fixed_clock.advance(dt,tick)
        notice.text=lan.status
    else:
        def tick(h):
            match.step(h,[None if context=='career' and profile['career']['kind']=='manager' else c,None]);c['switch']=False
        fixed_clock.advance(dt,tick);notice.text='' 
    for event in match.events:
        sounds.play(event)
        if event in ('goal','shot','tackle') and settings['vibration']:pad.rumble()
        if settings['narration'] and event in ('goal','shot','out','tackle'):sounds.say(event)
    match.events.clear();arena.draw(match,dt,cam,side)
    left,right=(nation,opponent) if not lan or lan.remote_team is None else ((nation,lan.remote_team) if side==0 else (lan.remote_team,nation))
    sec=int(match.remaining);txt=f'{NATIONS[left]}  {match.score[0]} : {match.score[1]}  {NATIONS[right]}   |   {sec//60:02}:{sec%60:02}'
    if txt!=last_hud:hud.text=txt;last_hud=txt
    if match.remaining<=0:finish()

def input(key):
    global switch_flag
    if page=='game':
        if key=='q':switch_flag=True
        elif key=='c':change_camera()
        elif key=='escape':pause()
        elif key=='m' and paused:leave()
    # F11 is handled by Ursina's built-in window input.

# Set frame cap through Panda3D's global clock.
from panda3d.core import ClockObject
_clock=ClockObject.get_global_clock()
_clock.set_mode(ClockObject.M_limited);_clock.set_frame_rate(settings['fps'])
menu();app.run()
