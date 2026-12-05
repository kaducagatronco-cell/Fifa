class FixedClock:
    def __init__(self,hz=60):self.tick=1/hz;self.acc=0
    def advance(self,elapsed,callback):
        self.acc+=max(0,min(.15,elapsed));n=0
        while self.acc+1e-9>=self.tick:
            callback(self.tick);self.acc-=self.tick;n+=1
        return n
