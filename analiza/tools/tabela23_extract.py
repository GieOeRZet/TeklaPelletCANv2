#!/usr/bin/env python3
"""Odczyt tabeli 23 rekordow (katalog 0x20008C50) ze stanu SRAM po rozruchu emulatora: set_number [+8], nazwa [+0xC], tabela presetow [+4] (PID,wartosc,typ po 12 B) i wspolna tabela limitow [+0] (PID,min,max po 20 B)."""
import sys,os,json,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import ui_session as U
os.makedirs(os.environ.get('ESTYMA_OUT','/tmp/pin_out'),exist_ok=True)
FW=os.environ.get('ESTYMA_FW',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','FW2213TK_kopia.bin'))
DD='/home/user/teklapelletcanv2/analiza/analiza_archiwum/FW2213TK-2026-11-22/data/'
pm={}
for r in csv.DictReader(open(DD+'pid_matrix_655.csv')):
    pm[int(r['pid'],16)]=r
s=U.UiSession(FW,None); s.boot(700)
rd=s.b.rd
def cstr(a,n=60):
    bs=bytearray()
    for k in range(n):
        c=rd(a+k,1)
        if c==0:break
        bs.append(c)
    return bs.decode('latin1')
# common table (rec[0], identical pointer for all 23) 20-byte entries: pid, min, tmin, max, tmax
common_ptr=set(rd(rd(0x20008C50+4*i)) for i in range(23)); assert len(common_ptr)==1
cp=common_ptr.pop(); common=[]
k=0
while True:
    a=cp+20*k; pid=rd(a,2)
    if pid==0: break
    common.append(dict(pid=pid,min=rd(a+4),min_t=rd(a+8),max=rd(a+12),max_t=rd(a+16))); k+=1
recs=[]
for i in range(23):
    p=rd(0x20008C50+4*i); sp=rd(p+4); setnum=rd(p+8,2); name=cstr(rd(p+0xC)); trip=[]; k=0
    while True:
        a=sp+12*k; pid=rd(a,2)
        if pid==0: break
        trip.append(dict(pid=pid,value=rd(a+4),type=rd(a+8))); k+=1
    recs.append(dict(index=i,record=p,set_number=setnum,name=name,preset_ptr=sp,preset=trip))
fb=rd(0x20008C50+4*23)
out=dict(catalog_ptr=0x20008C50,n_records=23,common_ptr=cp,common=common,records=recs,fallback_name_ptr=fb,fallback_name=cstr(fb))
json.dump(out,open(os.environ.get('ESTYMA_OUT','/tmp/pin_out')+'/t23_raw.json','w'),indent=1)
print(len(common),[len(r['preset']) for r in recs],hex(fb),out['fallback_name'])
