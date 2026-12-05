from pathlib import Path
import random, time, json
from ursina import Audio, destroy
class Sounds:
    def __init__(self,root):
        self.root=Path(root);self.enabled=True;self.music_enabled=True;self.track=None;self.index=-1;self.fx={};self.tracks=sorted((self.root/'assets/music').glob('*.wav'))
        self.voice=None;self.last_voice=0;self.previous={};self.phrases=json.loads((self.root/'assets/voice/phrases.json').read_text(encoding='utf8'));self.events={'click':range(0,3),'pass':range(3,7),'shot':list(range(7,11))+[37,38,39],'goal':list(range(11,15))+[30,31,32],'out':list(range(15,19))+[33,34],'switch':range(19,22),'tackle':list(range(22,25))+[35,36],'start':range(25,27),'end':range(27,30)}
    def play(self,event):
        if not self.enabled:return
        try:
            i=random.choice(self.events[event]); key=f'sound_{i:02}'
            if key not in self.fx:self.fx[key]=Audio('assets/'+key+'.wav',autoplay=False,volume=.35)
            self.fx[key].play()
        except Exception:pass
    def say(self,event):
        now=time.monotonic()
        if not self.enabled or now-self.last_voice<3.5:return
        options=[p for p in self.phrases.get(event,[]) if p['file']!=self.previous.get(event)]
        if not options:return
        item=random.choice(options);self.previous[event]=item['file'];self.last_voice=now
        try:
            if self.voice:self.voice.stop();destroy(self.voice)
            self.voice=Audio('assets/voice/'+item['file'],autoplay=True,volume=.65)
        except Exception:self.voice=None
    def next(self):
        if self.track:self.track.stop();destroy(self.track);self.track=None
        if not self.music_enabled or not self.tracks:return
        self.index=(self.index+1)%len(self.tracks)
        try:self.track=Audio('assets/music/'+self.tracks[self.index].name,autoplay=True,loop=True,volume=.15)
        except Exception:self.track=None
    def toggle(self):
        self.music_enabled=not self.music_enabled
        if self.music_enabled:self.next()
        elif self.track:self.track.stop();destroy(self.track);self.track=None
