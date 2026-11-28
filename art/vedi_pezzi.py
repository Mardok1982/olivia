from PIL import Image
import numpy as np
from scipy import ndimage as ndi
A='../app/src/main/assets/colora/'
out=Image.new('RGB',(5*370,472),'white')
for i in range(1,6):
    l=np.asarray(Image.open(f'{A}{i}/label.png'))[...,0].astype(int)
    lines=[x.strip().split('|') for x in open(f'{A}{i}/pezzi.txt') if not x.startswith('#')]
    cols=[tuple(int(c[1][k:k+2],16) for k in (1,3,5)) for c in lines if c[0]=='C']
    pal=np.full((256,3),255,np.uint8)
    for c in lines:
        if c[0]=='P': pal[int(c[1])]=cols[int(c[2])]
    img=pal[l].copy()
    edge=(ndi.grey_dilation(l,3)!=ndi.grey_erosion(l,3))
    img[edge]=(0,0,0)
    out.paste(Image.fromarray(img).resize((370,472)),((i-1)*370,0))
out.save('out/pezzi.png')
