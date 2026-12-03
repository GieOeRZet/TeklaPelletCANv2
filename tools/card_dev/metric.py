import sys, os
sys.argv=[sys.argv[0]]+sys.argv[1:]
from PIL import Image, ImageChops
import importlib.util
here='/home/user/teklapelletcanv2/tools/card_dev'
src=open(here+'/compare.py').read()
ns={}
# extract ORIG dict
import re
exec(src[src.index("R = os.path"):src.index("rows = []")].replace("os.path.dirname(__file__)","'"+here+"'"), {'os':os,'sys':sys,'out':''}, ns)
out=sys.argv[1]; res={}
for n,o in ns['ORIG'].items():
    f=os.path.join(out,'ours_%s.png'%n)
    if not os.path.exists(f) or not os.path.exists(o): continue
    a=Image.open(f).convert('RGB'); b=Image.open(o).convert('RGB').resize((480,272))
    d=ImageChops.difference(a,b).convert('L').point(lambda v:255 if v>40 else 0)
    res[n]=100*sum(1 for p in d.getdata() if p)/(480*272)
for k,v in sorted(res.items(),key=lambda x:-x[1]): print('%-12s %.1f'%(k,v))
