from PIL import Image, ImageDraw
import os
A='../app/src/main/assets/collage/'
rows=[]
for i in range(1,6):
    lines=[l.strip().split('|') for l in open(f'{A}{i}/oggetti.txt') if not l.startswith('#')]
    bg=Image.open(f'{A}{i}/sfondo.webp').convert('RGBA'); fig=Image.open(f'{A}{i}/figura.webp')
    full=bg.copy()
    for n,x,y,front,_ in lines:
        if front=='0':
            o=Image.open(f'{A}{i}/{n}.webp'); full.alpha_composite(o,(int(x)-o.width//2,int(y)-o.height//2))
    full.alpha_composite(fig)
    for n,x,y,front,_ in lines:
        if front=='1':
            o=Image.open(f'{A}{i}/{n}.webp'); full.alpha_composite(o,(int(x)-o.width//2,int(y)-o.height//2))
    row=Image.new('RGB',(1900,480),(155,137,182))
    row.paste(bg.convert('RGB').resize((370,472)),(0,4)); row.paste(full.convert('RGB').resize((370,472)),(375,4))
    x=760
    for n,*_ in lines:
        o=Image.open(f'{A}{i}/{n}.webp').convert('RGBA'); o.thumbnail((150,150))
        t=Image.new('RGBA',(155,180),(155,137,182,255)); t.alpha_composite(o,((155-o.width)//2,5)); ImageDraw.Draw(t).text((5,160),n,fill=(0,0,0))
        row.paste(t.convert('RGB'),(x,150)); x+=160
    rows.append(row)
out=Image.new('RGB',(1900,480*5))
for i,r in enumerate(rows): out.paste(r,(0,i*480))
out.save('out/collage_obj.png')
