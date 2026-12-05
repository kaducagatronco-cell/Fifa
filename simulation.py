"""Motor de futebol independente da renderização, coordenadas em metros."""
import math
import random

FORMATION=[(-47,0),(-33,-22),(-35,-7),(-35,7),(-33,22),(-14,-20),(-17,0),(-14,20),(-3,-18),(-4,0),(-3,18)]

def distance(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])
def direction(a,b):
    x,z=b[0]-a[0],b[1]-a[1]; m=math.hypot(x,z)
    return (x/m,z/m) if m>1e-8 else (0,0)
def clamp(x,a,b): return max(a,min(b,x))

class Match:
    def __init__(self, duration=180, difficulty=1, fixed=None, formation=0, ratings=None):
        self.ratings=ratings or [[75]*11,[75]*11]; self.remaining=duration; self.difficulty=difficulty; self.fixed=fixed; self.formation=formation
        self.score=[0,0]; self.goals=0; self.events=[]; self.possession=[0.,0.]; self.shots=[0,0]; self.passes=[0,0]
        self.style="Arcade"; self.wet=False; self.reset()
    def reset(self):
        base=list(FORMATION)
        if self.formation==1: base[7]=(-6,24); base[8]=(-19,-24)
        if self.formation==2: base[1]=(-25,-24); base[4]=(-25,24)
        self.homes=[[[x*(1 if t==0 else -1),z] for x,z in base] for t in range(2)]
        self.players=[[p.copy() for p in team] for team in self.homes]
        self.ball=[0.,0.]; self.height=.32; self.velocity=[0.,0.]; self.vy=0.; self.owner=None; self.cool=.55; self.selected=[9,9]; self.energy=[[100.]*11 for _ in range(2)]; self.last_touch=0; self.last_player=None
    def switch(self,t):
        if t==0 and self.fixed is not None:return
        candidates=sorted(range(1,11),key=lambda i:distance(self.players[t][i],self.ball))
        self.selected[t]=next((i for i in candidates if i!=self.selected[t]),candidates[0]); self.events.append('switch')
    def move(self,t,i,target,speed,dt):
        p=self.players[t][i]; dx,dz=direction(p,target); step=min(speed*dt,distance(p,target))
        p[0]=clamp(p[0]+dx*step,-51,51); p[1]=clamp(p[1]+dz*step,-33,33)
    def kick(self,t,target,power,lift=0,event='pass'):
        self.last_player=self.owner; self.owner=None; self.cool=.25; self.last_touch=t
        dx,dz=direction(self.ball,target); self.velocity=[dx*power,dz*power]; self.vy=lift
        self.events.append(event)
        if event=='shot':self.shots[t]+=1
        else:self.passes[t]+=1
    def step(self,dt,controls):
        if self.remaining<=0:return
        dt=min(dt,.05); self.remaining=max(0,self.remaining-dt); self.cool=max(0,self.cool-dt)
        if self.owner:self.possession[self.owner[0]]+=dt
        for t in range(2):
            attack=1 if t==0 else -1; c=controls[t]; team=self.players[t]
            if self.owner and self.owner[0]==t and not(t==0 and self.fixed is not None): self.selected[t]=self.owner[1]
            if t==0 and self.fixed is not None:self.selected[t]=self.fixed
            closest=min(range(1,11),key=lambda i:distance(team[i],self.ball))
            if c is None:self.selected[t]=closest
            elif c.get('switch'):self.switch(t)
            for i,p in enumerate(team):
                if c is not None and i==self.selected[t]:
                    dx,dz=c.get('x',0),c.get('z',0); length=math.hypot(dx,dz); speed=(8 if c.get('run') and self.energy[t][i]>0 else 5.7)*(.85+self.ratings[t][i]/500)
                    if length>0:self.move(t,i,(p[0]+dx/length*10,p[1]+dz/length*10),speed*min(1,length),dt)
                    self.energy[t][i]=clamp(self.energy[t][i]+dt*(-9 if c.get('run') and length else 4),0,100)
                    if self.owner==(t,i):
                        if c.get('shot'):self.kick(t,(attack*54,clamp(p[1]*.15,-3,3)),24 if c.get('placed') else 30,2 if c.get('placed') else 3,'shot')
                        elif c.get('pass') or c.get('lob') or c.get('through'):
                            others=[j for j in range(1,11) if j!=i]; target=min(others,key=lambda j:distance(team[j],(p[0]+dx*8+attack*4,p[1]+dz*8)))
                            dest=team[target].copy()
                            if c.get('through'):dest[0]+=attack*5
                            self.kick(t,dest,18 if c.get('lob') or c.get('through') else 15,5 if c.get('lob') else 0,'pass')
                    elif c.get('tackle') and self.owner and self.owner[0]!=t and distance(p,self.ball)<(1.8 if self.style=='Simulação' else 2.5) and not (controls[1-t] or {}).get('protect'):
                        self.owner=(t,i); self.events.append('tackle')
                    continue
                if i==0:
                    target=(attack*-49,clamp(self.ball[1],-4,4))
                elif self.owner==(t,i):
                    target=(attack*53,p[1]*.7)
                    if attack*p[0]>31 and random.random()<dt*2:self.kick(t,(attack*54,random.uniform(-3,3)),25,2,'shot')
                    elif random.random()<dt*.3:
                        j=min((j for j in range(1,11) if j!=i),key=lambda j:distance(team[j],(p[0]+attack*12,p[1]))); self.kick(t,team[j],15,0,'pass')
                elif i==closest and (not self.owner or self.owner[0]!=t):target=self.ball
                else:
                    h=self.homes[t][i]; target=(clamp(h[0]+self.ball[0]*.38,-47,47),clamp(h[1]+self.ball[1]*.18,-30,30))
                speed=4.4+.32*self.difficulty if t==1 else 5.1
                self.move(t,i,target,speed*(.85+self.ratings[t][i]/500),dt)
        if self.owner is not None:
            t,i=self.owner; p=self.players[t][i]; self.ball=[p[0]+(.75 if t==0 else -.75),p[1]]; self.height=.32; self.velocity=[0,0]; self.vy=0
            if i==0 and (controls[t] is None or self.fixed is not None):self.kick(t,self.players[t][6],19,4,'pass')
        else:
            for j in range(2):self.ball[j]+=self.velocity[j]*dt; self.velocity[j]*=max(0,1-dt*(.4 if self.height>.4 else (.85 if self.wet else 1.25)))
            self.height+=self.vy*dt; self.vy-=9.81*dt
            if self.height<.32:self.height=.32; self.vy=max(0,-self.vy*.28) if abs(self.vy)>1 else 0
            if self.cool<=0 and self.height<1.5:
                nearest=min(((t,i) for t in range(2) for i in range(11)),key=lambda a:distance(self.players[a[0]][a[1]],self.ball))
                if distance(self.players[nearest[0]][nearest[1]],self.ball)<1.35:
                    self.owner=nearest; self.last_touch=nearest[0]
        x,z=self.ball
        if abs(x)>52.5:
            if abs(z)<3.66 and self.height<2.44:
                t=0 if x>0 else 1; self.score[t]+=1; self.goals+=int(t==0 and self.last_player==(0,self.fixed)); self.events.append('goal'); self.reset()
            else:
                self.ball=[clamp(x,-50,50),clamp(z,-30,30)]; self.owner=None; self.velocity=[0,0]; self.height=.32; self.cool=.25; self.events.append('out')
        elif abs(z)>34:
            self.ball[1]=clamp(z,-32,32); self.owner=None; self.velocity=[0,0]; self.height=.32; self.cool=.25; self.events.append('out')
    def snapshot(self):
        return dict(players=self.players,ball=self.ball,height=self.height,score=self.score,remaining=self.remaining,selected=self.selected,owner=self.owner,energy=self.energy,shots=self.shots,passes=self.passes)
    def restore(self,s):
        for k in ('players','ball','height','score','remaining','selected','owner','energy','shots','passes'):setattr(self,k,s[k])
