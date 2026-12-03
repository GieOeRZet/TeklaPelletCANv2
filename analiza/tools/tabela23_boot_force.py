#!/usr/bin/env python3
"""Rozruch emulatora z wymuszonym numerem zestawu (hak na 0x0802446C wpisuje numer do 0x20021FBA przed zastosowaniem presetow) i zrzut tabeli runtime (min,max,default) dla 660 PID-ow. Uzycie: tabela23_boot_force.py 7 10 18 ... ; set 7 = brak w katalogu (domyslne statyczne)."""
import sys,os,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ui_session as U
os.makedirs(os.environ.get('ESTYMA_OUT','/tmp/pin_out'),exist_ok=True)
from unicorn import UC_HOOK_CODE
FW=os.environ.get('ESTYMA_FW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','FW2213TK_kopia.bin')); OBJ=0x20021FA0
raw=json.load(open(os.environ.get('ESTYMA_OUT','/tmp/pin_out')+'/t23_raw.json'))
def table(s):
    base=0x20008D84+8; out={}
    for i in range(660):
        a=base+i*0x2C; pid=s.b.rd(a)
        out[pid]=(s.b.rd(a+0xC),s.b.rd(a+0x14),s.b.rd(a+0x1C))
    return out
res={}
sets=[int(x) for x in sys.argv[1:]]
for force in sets:
    s=U.UiSession(FW,None); calls=[]
    def h(uc,a,sz,ud):
        calls.append(s.b.rd(OBJ+0x1A,2))
        if force is not None: s.b.wr(OBJ+0x1A,force,2)
    s.b.mu.hook_add(UC_HOOK_CODE,h,begin=0x0802446C,end=0x0802446C)
    s.boot(700)
    res[str(force)]=dict(apply_calls=calls,setnum_after=s.b.rd(OBJ+0x1A,2),table={hex(k):v for k,v in table(s).items()})
    print(force,calls,flush=True)
json.dump(res,open(''+os.environ.get('ESTYMA_OUT','/tmp/pin_out')+'/boot_force_all.json','w'))
