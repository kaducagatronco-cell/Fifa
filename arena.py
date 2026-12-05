from ursina import Entity, color, Vec3, Mesh, camera
import math

KITS=[(242,208,40),(95,174,232),(28,51,113),(238,238,238),(177,35,46),(192,38,37),(245,245,245),(71,162,205),(248,208,43),(235,208,53),(188,28,42),(25,55,126),(24,128,80),(195,33,38),(28,56,130),(200,35,45),(236,196,45),(245,245,245),(177,26,49),(29,151,70),(205,32,46),(245,245,245),(236,242,236),(240,236,232),(236,111,26),(183,31,52),(177,35,40),(206,32,44),(238,112,24),(232,235,235)]

KITS += [(65+(i*31)%180,55+(i*71)%185,45+(i*47)%190) for i in range(18)]

def rgb(c):return color.rgb(*c)
def box(parent,pos,size,c):return Entity(parent=parent,model='cube',position=pos,scale=size,color=c)
def line(parent,a,b,width=.12,c=color.white):
    dx=b[0]-a[0];dz=b[1]-a[1]
    return Entity(parent=parent,model='cube',position=((a[0]+b[0])/2,.022,(a[1]+b[1])/2),scale=(width,.025,math.hypot(dx,dz)),rotation_y=math.degrees(math.atan2(dx,dz)),color=c)

class Athlete:
    def __init__(self,parent,kit,number,side):
        self.root=Entity(parent=parent);self.last=(0,0);self.phase=0
        skin=[(207,158,112),(120,79,48),(235,186,140),(164,111,77)][number%4]
        box(self.root,(0,1.15,0),(.66,.68,.42),kit)
        box(self.root,(0,.72,0),(.61,.28,.42),color.rgb(32,43,63))
        Entity(parent=self.root,model='sphere',position=(0,1.72,0),scale=.48,color=rgb(skin))
        box(self.root,(0,1.91,-.035),(.37,.12,.36),color.rgb(48,32,25))
        self.legs=[];self.arms=[]
        for sign in (-1,1):
            leg=Entity(parent=self.root,position=(sign*.18,.67,0));box(leg,(0,-.22,0),(.22,.46,.24),rgb(skin));box(leg,(0,-.52,.06),(.24,.14,.38),color.rgb(25,27,29));self.legs.append(leg)
            arm=Entity(parent=self.root,position=(sign*.42,1.39,0),rotation_z=sign*10);box(arm,(0,-.15,0),(.2,.31,.23),kit);box(arm,(0,-.39,0),(.16,.25,.18),rgb(skin));self.arms.append(arm)
        self.marker=Entity(parent=self.root,model='sphere',position=(0,2.35,0),scale=.23,color=color.azure if side==0 else color.orange,enabled=False)
    def update_pose(self,p,selected,dt):
        dx=p[0]-self.last[0];dz=p[1]-self.last[1];moving=math.hypot(dx,dz)>.007
        self.root.position=(p[0],0,p[1]);self.marker.enabled=selected
        if moving:self.root.rotation_y=math.degrees(math.atan2(dx,dz));self.phase+=dt*12
        swing=math.sin(self.phase)*32 if moving else 0
        for i in range(2):self.legs[i].rotation_x=swing*(1 if i==0 else -1);self.arms[i].rotation_x=-self.legs[i].rotation_x
        self.last=tuple(p)

class Arena:
    def __init__(self):
        self.root=Entity(enabled=False);self.people=None;self.detail=Entity(parent=self.root);self.kits=None;self.modules=[];self.variant=-1
        box(self.root,(0,-.25,0),(122,.45,88),color.rgb(34,91,48))
        for i in range(12):
            Entity(parent=self.root,model='cube',position=(-48.125+i*8.75,-.045,0),scale=(8.75,.08,68),texture='assets/grass.png',color=color.rgb(210,235,210) if i%2 else color.white)
        for x in (-52.5,52.5):line(self.root,(x,-34),(x,34))
        for z in (-34,34):line(self.root,(-52.5,z),(52.5,z))
        line(self.root,(0,-34),(0,34))
        for i in range(48):
            a=i*math.tau/48;b=(i+1)*math.tau/48;line(self.root,(9.15*math.cos(a),9.15*math.sin(a)),(9.15*math.cos(b),9.15*math.sin(b)))
        for side in (-1,1):
            x=side*52.5
            for depth,half in ((16.5,20.16),(5.5,9.16)):
                edge=x-side*depth;line(self.root,(x,-half),(edge,-half));line(self.root,(edge,-half),(edge,half));line(self.root,(edge,half),(x,half))
            for z in (-3.66,3.66):box(self.root,(x,1.22,z),(.13,2.44,.13),color.white);box(self.root,(x+side*1.8,1.22,z),(.10,2.44,.10),color.light_gray)
            box(self.root,(x,2.44,0),(.13,.13,7.45),color.white)
            for i in range(13):box(self.root,(x+side*1.8,1.22,-3.6+i*.6),(.025,2.44,.025),color.light_gray)
            for i in range(6):box(self.root,(x+side*1.8,i*.48,0),(.025,.025,7.3),color.light_gray)
        for s in (-1,1):
            for i in range(5):
                box(self.root,(0,.35+i*.42,s*(38+i*1.2)),(115,.7+i*.8,1.25),color.rgb(51+i*7,65+i*7,80+i*7))
            for x in range(-52,53,8):
                box(self.detail,(x,2.9,s*43),(5,.45,.7),color.rgb(45+(x%3)*60,105,155))
            for x in (-58,58):
                box(self.root,(x,6,s*42),(.55,12,.55),color.gray);box(self.root,(x,12,s*42),(3,.8,1),color.rgb(240,239,211))
        self.ball=Entity(parent=self.root,model='sphere',scale=.55,color=color.white,texture='assets/ball.png')
        self.shadow=Entity(parent=self.root,model='quad',rotation_x=90,scale=.65,y=.035,color=color.rgba(0,0,0,95))
    def configure(self,variant):
        if self.variant==variant:return
        from ursina import destroy
        for item in self.modules:destroy(item)
        self.modules=[];self.variant=variant
        for side in (-1,1):
            for row in range(variant*3):
                self.modules.append(box(self.root,(0,3.1+row*.65,side*(44+row*1.35)),(115,.6,1.2),color.rgb(56+row*4,72+row*4,92+row*4)))
            if variant==2:
                self.modules.append(box(self.root,(0,10,side*48),(118,.4,12),color.rgb(74,87,105)))
        for side in (-1,1):
            self.modules.append(box(self.root,(side*60,4,0),(1.2,5,70),color.rgb(45,65,81)))
    def setup(self,a,b):
        from ursina import destroy
        if self.kits==(a,b):return
        if self.people:
            for team in self.people:
                for player in team:destroy(player.root)
        c1=KITS[a];c2=KITS[b]
        if sum(abs(x-y) for x,y in zip(c1,c2))<140:c2=(30,85,215) if sum(c1)>350 else (245,225,65)
        self.people=[[Athlete(self.root,rgb(c if i else ((43,160,100) if t==0 else (225,112,36))),i,t) for i in range(11)] for t,c in enumerate((c1,c2))];self.kits=(a,b)
    def draw(self,m,dt,view=0,side=0):
        for t in range(2):
            for i,p in enumerate(m.players[t]):self.people[t][i].update_pose(p,i==m.selected[t],dt)
        self.ball.position=(m.ball[0],m.height,m.ball[1]);self.shadow.position=(m.ball[0],.035,m.ball[1])
        x,z=m.ball
        if view==0:target=Vec3(x*.42,0,z*.25);pos=Vec3(x*.42,56,-65+z*.25)
        elif view==1:target=Vec3(x,0,z);pos=Vec3(x,78,z-.1)
        else:
            p=m.players[side][m.selected[side]];target=Vec3(p[0]+(7 if side==0 else -7),1,p[1]);pos=Vec3(p[0]+(-16 if side==0 else 16),10,p[1]-12)
        camera.position=pos;camera.look_at(target)
