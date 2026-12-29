"""Generate 1200x630 Open Graph cards: blog/og/<slug>.jpg for every post and og-default.jpg.

Run from anywhere: python3 scripts/generate_og_cards.py [slug ...] (needs Pillow and macOS system fonts).
With slugs, only those post cards are redrawn and og-default.jpg is left alone.
New posts must point og:image, twitter:image and the BlogPosting "image" at blog/og/<slug>.jpg.
"""
import re,glob,html,os,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
F='/System/Library/Fonts/Supplemental/'
bold=lambda n:ImageFont.truetype(F+'Arial Bold.ttf',n)
reg=lambda n:ImageFont.truetype(F+'Arial.ttf',n)
mono=lambda n:ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',n)
BG=(10,25,47); BG2=(17,34,64); TEAL=(100,255,218); HEAD=(204,214,246); TXT=(136,146,176)
W,H=1200,630
def base():
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
    for y in range(H):
        t=y/H; d.line([(0,y),(W,y)],fill=tuple(int(BG[i]*(1-t)+BG2[i]*t) for i in range(3)))
    d.rectangle([0,0,10,H],fill=TEAL)
    return im,d
def wrap(d,text,font,maxw):
    words=text.split(); lines=[]; cur=''
    for w in words:
        t=(cur+' '+w).strip()
        if d.textlength(t,font=font)<=maxw: cur=t
        else: lines.append(cur); cur=w
    if cur: lines.append(cur)
    return lines
def card(title,tags,date,out):
    im,d=base()
    d.text((80,64),'HUMZA TAREEN  ·  ENGINEERING BLOG',font=mono(22),fill=TEAL)
    for size in (64,58,52,46,42):
        f=bold(size); lines=wrap(d,title,f,1040)
        if len(lines)<=4: break
    lines=lines[:4]
    y=150; lh=int(size*1.18)
    for ln in lines: d.text((80,y),ln,font=f,fill=HEAD); y+=lh
    ty=H-110; x=80
    for t in tags[:4]:
        tf=mono(20); tw=d.textlength(t,font=tf)
        if x+tw+36>W-80: break
        d.rounded_rectangle([x,ty,x+tw+28,ty+40],radius=20,fill=(20,48,62),outline=(40,90,95))
        d.text((x+14,ty+8),t,font=tf,fill=TEAL); x+=tw+44
    d.text((80,H-56),'humzatareen.com',font=reg(22),fill=TXT)
    if date: d.text((W-80-d.textlength(date,font=reg(22)),H-56),date,font=reg(22),fill=TXT)
    im.save(out,'JPEG',quality=86,optimize=True,progressive=True)
os.makedirs('blog/og',exist_ok=True)
n=0
only=set(sys.argv[1:])
for p in sorted(glob.glob('blog/*.html')):
    if only and os.path.basename(p)[:-5] not in only: continue
    s=open(p).read()
    t=re.search(r'<meta property="og:title" content="([^"]*)"',s)
    if not t: continue
    title=html.unescape(t.group(1))
    tags=[html.unescape(x) for x in re.findall(r'<span class="blog-tag">([^<]*)</span>',s)]
    dm=re.search(r'<time datetime="[^"]*"[^>]*>([^<]*)</time>',s)
    slug=os.path.basename(p)[:-5]
    card(title,tags,dm.group(1) if dm else '',f'blog/og/{slug}.jpg'); n+=1
if only:
    print(n,'cards'); sys.exit()
# default card with photo
im,d=base()
ph=Image.open('suit-blue-bg.jpg').convert('RGB'); ph=ph.resize((int(ph.width*630/ph.height),630))
ph=ph.crop(((ph.width-470)//2,0,(ph.width-470)//2+470,630)); im.paste(ph,(W-470,0))
d.text((70,90),'HUMZA TAREEN',font=mono(26),fill=TEAL)
d.text((70,150),'AI Engineer',font=bold(72),fill=HEAD)
d.text((70,240),'& Researcher',font=bold(72),fill=HEAD)
for i,l in enumerate(['LLM agents, evaluation pipelines and','production AI systems. IEEE-published','researcher in explainable medical AI.']):
    d.text((70,360+i*42),l,font=reg(30),fill=TXT)
d.text((70,H-70),'humzatareen.com',font=reg(26),fill=TEAL)
im.save('og-default.jpg','JPEG',quality=86,optimize=True,progressive=True)
print(n,'cards')
