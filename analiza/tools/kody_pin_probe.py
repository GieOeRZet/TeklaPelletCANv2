#!/usr/bin/env python3
"""Kody PIN 1992/6666/numery zestawow w emulatorze: z punktu kontrolnego menu L1 (ui_prepare_cfg.py FW /tmp/L1 1) otwiera okno Wpisz PIN, wpisuje kod, OK, loguje stan obiektu 0x20021FA0 (+7 = PID 0x0005, +0x1A = PID 0x0004, +0x24 = PID 0x3718), wywolania funkcji i ramki CAN 0x584. Uzycie: ESTYMA_IDLE_FAST=1 python3 -I tools/kody_pin_probe.py KOD TICKI TAG. Tylko emulator."""
import sys,os,pickle,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ui_session as U
os.makedirs(os.environ.get('ESTYMA_OUT','/tmp/pin_out'),exist_ok=True)
from PIL import Image
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
FW=os.environ.get('ESTYMA_FW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','FW2213TK_kopia.bin')); D=os.environ.get('ESTYMA_L1','/tmp/L1'); OBJ=0x20021FA0
HK={0x08028634:'pin_handler',0x0802446C:'apply_all(0x0801446C)',0x08024494:'apply_B(0x08014494)',0x080243DE:'set_limits_table',0x08024416:'set_defaults_table',0x0802443E:'fn_0802443E',0x08021748:'set_min_max',0x080217B4:'set_default',0x08025198:'alarm_raise',0x08025104:'alarm_clear'}
def table(s):
    base=0x20008D84+8; out={}
    for i in range(660):
        a=base+i*0x2C; pid=s.b.rd(a)
        out[pid]=dict(storage=s.b.rd(a+4),type=s.b.rd(a+8),min=s.b.rd(a+0xC),max=s.b.rd(a+0x14),default=s.b.rd(a+0x1C))
    for pid,r in out.items():
        n={1:1,2:2,3:4,4:2,5:4}.get(r['type'],4)
        try: r['value']=s.b.rd(r['storage'],n)
        except Exception: r['value']=None
    return out
code=int(sys.argv[1]); wait=int(sys.argv[2]); tag=sys.argv[3]
s=U.UiSession.from_checkpoint(FW, D+'/menu.state', None)
log=[]
def mk(name):
    def h(uc,a,sz,ud): log.append((name,uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R1)))
    return h
for a,n in HK.items(): s.b.mu.hook_add(UC_HOOK_CODE,mk(n),begin=a,end=a)
s.wait(120)
nav=U.ListNav(s); nav.tall=Image.open(D+'/menu_tall.png'); nav.rows=pickle.load(open(D+'/rows.pkl','rb'))
s.tap(450,20,settle=900); s.wait(300); s.tap(34,235,settle=900); s.wait(300)
nav.tap_row_from_top(12); s.wait(900)
T0=table(s); tx0=len(s.can2.tx); log.clear()
for x,d in zip([90,170,250,330],[int(c) for c in '%04d'%code]):
    for _ in range(d): s.tap(x,100,hold=150,settle=100); s.wait(100)
s.wait(300); s.tap(415,230,hold=150,settle=600); s.wait(wait)
T1=table(s); tx=[(hex(f[0]) if isinstance(f,tuple) else f) for f in s.can2.tx[tx0:]] if True else []
diff={hex(p):dict(before=T0[p],after=T1[p]) for p in T0 if T0[p]!=T1[p]}
full=[dict(id=f['id'],data=f['data'].hex(),tick=f['tick']) for f in s.can2.tx[tx0:]]
res=dict(full_tx=full,code=code,wait=wait,hook_calls=[l for l in log],n_can_tx=len(s.can2.tx)-tx0,can_tx_sample=[str(f) for f in s.can2.tx[tx0:tx0+12]],table_diff=diff,setnum=s.b.rd(OBJ+0x1A,2))
json.dump(res,open(''+os.environ.get('ESTYMA_OUT','/tmp/pin_out')+'/p3_%s.json'%tag,'w'),default=str)
print(tag,'hooks',[l[0] for l in log][:20],'ncan',res['n_can_tx'],'ndiff',len(diff),'setnum',res['setnum'])
