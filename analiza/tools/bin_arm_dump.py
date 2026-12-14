"""Dezasembler Thumb-2 (capstone) z rozwiazaniem literalow pc-relative: python3 -I analiza/tools/bin_arm_dump.py 0x8058e20 0x8058ef0 (adres kodu = offset pliku + 0x8000000). NIE nazywac pliku dis.py (koliduje z modulem standardowym)."""
import sys,struct
from capstone import *
d=open(''+__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','FW2213TK_kopia.bin')+'','rb').read()
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB|CS_MODE_MCLASS); md.detail=True
def run(a,b):
    for i in md.disasm(d[a-0x8000000:b-0x8000000],a):
        extra=''
        if i.mnemonic.startswith('ldr') and 'pc' in i.op_str and '#' in i.op_str:
            imm=int(i.op_str.split('#')[1].rstrip(']'),0); base=(i.address+4)&~3; v=struct.unpack('<I',d[base+imm-0x8000000:base+imm-0x8000000+4])[0]; extra=f'   ; =0x{v:x}'
        print(f'{i.address:08x}  {i.mnemonic:7s} {i.op_str}{extra}')
run(int(sys.argv[1],16),int(sys.argv[2],16))
