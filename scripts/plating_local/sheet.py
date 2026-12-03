import sys,numpy as np
from PIL import Image, ImageDraw
import render_proxy as RP, preview_lib as PL
ids=[int(x) for x in sys.argv[1].split(',')]; cam=int(sys.argv[2]); out=sys.argv[3]; ncol=int(sys.argv[4]) if len(sys.argv)>4 else 2
cells=[]
for i in ids:
    nat,d,tid,dd=PL.pair(i)
    a=RP.render(tid,dd,cam,w_px=240); b=RP.render(nat,d,cam,w_px=240)
    c=Image.new('RGB',(a.width+b.width+6,a.height+16),(255,255,255)); c.paste(a,(0,16)); c.paste(b,(a.width+6,16))
    ImageDraw.Draw(c).text((4,2),f"s98{i:04d}: tidy proxy (left) | natural (right) | {nat['container']['kind']} {len(nat['items'])} items | modes {[r['mode'] for r in nat['plating']['items']]}",fill=(0,0,0))
    cells.append(np.array(c))
rows=[]
for k in range(0,len(cells),ncol):
    r=cells[k:k+ncol]
    while len(r)<ncol: r.append(np.full_like(cells[0],255))
    rows.append(np.concatenate(r,1))
Image.fromarray(np.concatenate(rows,0)).save(out)
