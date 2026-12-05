"""LAN por UDP, anfitrião autoritativo; apenas em rede confiável."""
import socket,json,time
from teams import NATIONS
PORT=27842
class LAN:
    def __init__(self,mode,team,ip=''):
        self.mode=mode; self.team=team; self.peer=None; self.remote_team=None; self.remote={}; self.status='Aguardando conexão'; self.last=0; self.sent=0
        self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        try:
            self.sock.bind(('0.0.0.0',PORT if mode=='host' else 0)); self.sock.setblocking(False)
            if mode=='client':self.peer=(socket.gethostbyname(ip),PORT)
        except OSError:self.sock.close(); raise
    def send(self,data,addr=None):
        if addr or self.peer:
            try:self.sock.sendto(json.dumps(data,separators=(',',':')).encode(),addr or self.peer)
            except OSError:pass
    def tick(self,match,ctrl):
        now=time.monotonic()
        for _ in range(32):
            try:raw,addr=self.sock.recvfrom(16000)
            except (BlockingIOError,OSError):break
            try:
                d=json.loads(raw)
                if self.mode=='host' and d['kind']=='input' and (not self.peer or addr==self.peer):
                    if d['team']==self.team:self.send({'kind':'reject'},addr);continue
                    if not 0<=int(d['team'])<len(NATIONS):continue
                    self.peer=addr; self.remote_team=int(d['team']); c=d['ctrl']; self.remote={k:bool(c.get(k)) for k in ('run','shot','pass','lob','switch','tackle','through','placed','protect')}; self.remote.update({k:max(-1,min(1,float(c.get(k,0)))) for k in ('x','z')}); self.last=now
                elif self.mode=='client' and addr==self.peer:
                    if d['kind']=='reject':self.status='Seleção igual! Escolha outra.';return False
                    if d['kind']=='state':match.restore(d['state']);self.remote_team=int(d['team']);self.last=now
            except (ValueError,KeyError,TypeError,IndexError,AttributeError):continue
        if now-self.sent>.04:
            self.sent=now
            if self.mode=='client':self.send(dict(kind='input',team=self.team,ctrl=ctrl))
            elif self.peer:self.send(dict(kind='state',team=self.team,state=match.snapshot()))
        self.status='Conectado' if now-self.last<3 else 'Aguardando conexão'
        return True
    def close(self):self.sock.close()

def local_ip():
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:s.connect(('192.0.2.1',80));return s.getsockname()[0]
    except OSError:return 'Consulte ipconfig'
