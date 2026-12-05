"""Entrada SDL2, sem segunda janela, com fallback para teclado."""
import math,time,os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS','1')
class Gamepad:
    def __init__(self):
        self.dev=None;self.last_scan=0;self.previous={};self.pg=None;self.api=None
        try:
            import pygame as pg
            from pygame._sdl2 import controller
            pg.display.init();pg.joystick.init();controller.init();self.pg=pg;self.api=controller
        except Exception:pass
    def poll(self,dead=.12):
        if not self.pg:return {},set()
        pg=self.pg;api=self.api
        try:
            pg.event.pump();pg.event.clear()
            if self.dev and not self.dev.attached():self.dev=None;self.previous={}
            if self.dev is None and time.monotonic()-self.last_scan>1:
                self.last_scan=time.monotonic()
                for i in range(pg.joystick.get_count()):
                    if api.is_controller(i):self.dev=api.Controller(i);break
            if not self.dev:return {},set()
            def axis(name):return max(-1,min(1,self.dev.get_axis(getattr(pg,'CONTROLLER_AXIS_'+name))/32767))
            def button(name):return bool(self.dev.get_button(getattr(pg,'CONTROLLER_BUTTON_'+name)))
            x,z=axis('LEFTX'),-axis('LEFTY');m=math.hypot(x,z)
            if m<=dead:x=z=0
            else:
                s=min(1,(m-dead)/(1-dead))/m;x*=s;z*=s
            buttons={k:button(v) for k,v in {'pass':'A','shot':'B','lob':'X','through':'Y','switch':'LEFTSHOULDER','placed':'RIGHTSHOULDER','pause':'START','camera':'BACK','up':'DPAD_UP','down':'DPAD_DOWN','left':'DPAD_LEFT','right':'DPAD_RIGHT'}.items()}
            edges={k for k,v in buttons.items() if v and not self.previous.get(k)};self.previous=buttons
            return dict(x=x,z=z,run=axis('TRIGGERRIGHT')>.4,protect=axis('TRIGGERLEFT')>.4,tackle=buttons['lob'],**buttons),edges
        except Exception:self.dev=None;return {},set()
    def rumble(self):
        try:self.dev.as_joystick().rumble(.35,.65,160)
        except Exception:pass
