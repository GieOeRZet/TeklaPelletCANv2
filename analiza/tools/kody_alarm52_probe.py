#!/usr/bin/env python3
"""Test alarmu 52 (Zalecany coroczny przeglad kotla): PID 0x3718 (Next service date) = 0 / przeszlosc / przyszlosc -> wywolania raise/clear alarmu 0x34. Tylko emulator (zapis do pamieci emulatora symuluje uplyw czasu)."""
import sys,os,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ui_session as U
os.makedirs(os.environ.get('ESTYMA_OUT','/tmp/pin_out'),exist_ok=True)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1
FW=os.environ.get('ESTYMA_FW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','FW2213TK_kopia.bin')); D=os.environ.get('ESTYMA_L1','/tmp/L1'); OBJ=0x20021FA0
res={}
for name,val in (('control_0',0),('past_1',1),('future_now+365d',975542400+31536000),('pin1992_like_now+365d_then_past',None)):
    s=U.UiSession.from_checkpoint(FW, D+'/menu.state', None)
    log=[]
    def mk(n):
        def h(uc,a,sz,ud):
            if uc.reg_read(UC_ARM_REG_R1)==0x34: log.append((n,s.n))
        return h
    s.b.mu.hook_add(UC_HOOK_CODE,mk('raise52'),begin=0x08025198,end=0x08025198)
    s.b.mu.hook_add(UC_HOOK_CODE,mk('clear52'),begin=0x08025104,end=0x08025104)
    s.wait(300)
    if val is None: val=975542400+31536000
    s.set_local(0x3718,val); s.wait(3000)
    if name.startswith('pin1992'):
        s.set_local(0x3718,1); s.wait(3000)
    res[name]=dict(set=val,raise52=sum(1 for l in log if l[0]=='raise52'),clear52=sum(1 for l in log if l[0]=='clear52'),obj24=s.b.rd(OBJ+0x24),obj28=s.b.rd(OBJ+0x28),obj2c=s.b.rd(OBJ+0x2C,1))
    print(name,res[name],flush=True)
json.dump(res,open(''+os.environ.get('ESTYMA_OUT','/tmp/pin_out')+'/alarm52.json','w'),indent=1)
