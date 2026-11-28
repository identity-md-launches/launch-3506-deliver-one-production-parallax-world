#!/usr/bin/env python3
"""PEPE RUN original pixel scenery. Python 3 standard library; no network or packages.
Edit PALETTES and the three world functions. Coordinates are cell-local pixels.
Generated SVG groups are also editable in vector editors. Never use smoothing.
"""
from pathlib import Path
import math, random, json, struct, zlib, hashlib

ROOT = Path(__file__).resolve().parent
W, H, GROUND = 320, 128, 104
PALETTES = [
 dict(sky=['#091922','#102630','#15323a','#193b40'], haze='#21474a', moon='#779a8d', cloud='#1b3b43', back='#193c40', mid='#133035', edge='#28504c', detail='#31615b', near='#0b2027', rim='#234139', dirt='#09171f', stone='#142c32'),
 dict(sky=['#101322','#181c32','#24243d','#302c44'], haze='#34304a', moon='#686681', cloud='#292940', back='#242c45', mid='#18273a', edge='#293f50', detail='#386072', near='#0c1929', rim='#273b4b', dirt='#09121f', stone='#142335'),
 dict(sky=['#0c1229','#131c37','#1c2947','#263451'], haze='#30425a', moon='#7b8aa0', cloud='#24324d', back='#23314d', mid='#19283f', edge='#344457', detail='#46596b', near='#0d1a2b', rim='#2c3a4d', dirt='#0a1322', stone='#19283b'),
]

def rgba(c):
    if isinstance(c, tuple): return c
    return tuple(bytes.fromhex(c.lstrip('#'))) + (255,)

def play_area_grade(c):
    """Cap scenery luminance at .052 from y64 down, retaining hue and pixel edges.
    This protects green/gold/violet fills at every independent parallax phase.
    The stars, moon and high signage remain unchanged. No transparent RGB bleed.
    """
    def lum(rgb):
        def linear(v):
            v=v/255
            return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
        return sum(a*linear(v) for a,v in zip([.2126,.7152,.0722],rgb))
    cache={}
    for y in range(64,H):
        for x in range(W):
            col=c.pixel(x,y)
            if col[3]:
                if col not in cache:
                    rgb=col[:3]
                    while lum(rgb)>.052: rgb=tuple(max(0,v-1) for v in rgb)
                    cache[col]=rgb+(255,)
                c.dot(x,y,cache[col])

class Canvas:
    def __init__(self,w=W,h=H): self.w=w; self.h=h; self.p=bytearray(w*h*4)
    def dot(self,x,y,c):
        if 0<=y<self.h:
            k=(y*self.w+(x%self.w))*4; self.p[k:k+4]=bytes(rgba(c))
    def rect(self,x,y,w,h,c):
        for yy in range(max(0,y),min(self.h,y+h)):
            for xx in range(x,x+w): self.dot(xx,yy,c)
    def line(self,x,y,xx,yy,c,width=1):
        dx=abs(xx-x); sx=1 if x<xx else -1; dy=-abs(yy-y); sy=1 if y<yy else -1; err=dx+dy
        while True:
            self.rect(x,y,width,width,c)
            if x==xx and y==yy: break
            e=2*err
            if e>=dy: err+=dy; x+=sx
            if e<=dx: err+=dx; y+=sy
    def ellipse(self,x,y,rx,ry,c):
        for yy in range(y-ry,y+ry+1):
            for xx in range(x-rx,x+rx+1):
                if ((xx-x)/rx)**2+((yy-y)/ry)**2<=1: self.dot(xx,yy,c)
    def poly(self,pts,c):
        for y in range(max(0,min(p[1] for p in pts)), min(self.h,max(p[1] for p in pts)+1)):
            xs=[]
            for a,b in zip(pts,pts[1:]+pts[:1]):
                if a[1]<=y<b[1] or b[1]<=y<a[1]: xs.append(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
            xs.sort()
            for a,b in zip(xs[::2],xs[1::2]): self.rect(math.ceil(a),y,max(0,math.ceil(b)-math.ceil(a)),1,c)
    def paste(self,src,x,y):
        for yy in range(src.h):
            for xx in range(src.w):
                k=(yy*src.w+xx)*4; col=tuple(src.p[k:k+4])
                if col[3]: self.dot(x+xx,y+yy,col)
    def pixel(self,x,y):
        k=(y*self.w+x)*4; return tuple(self.p[k:k+4])

def png(c,path,scale=1):
    def chunk(t,b): return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    rows=[]
    for y in range(c.h):
        row=bytes(c.p[y*c.w*4:(y+1)*c.w*4])
        if scale>1: row=b''.join(row[i:i+4]*scale for i in range(0,len(row),4))
        rows.extend([b'\0'+row]*scale)
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',c.w*scale,c.h*scale,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows),9))+chunk(b'IEND',b'')
    path.write_bytes(data)

def sky(world):
    p=PALETTES[world]; c=Canvas(); rng=random.Random(901+world)
    for y in range(H): c.rect(0,y,W,1,p['sky'][min(3,y//26)])
    # Sparse stars deliberately stay above the central play corridor.
    for _ in range(60 if world==2 else 33):
        x=rng.randrange(4,316); y=rng.randrange(3,62)
        c.dot(x,y, ['#49606b','#385364','#5b657e'][world])
    mx,my=[(245,27),(65,29),(244,26)][world]
    c.ellipse(mx,my,15,15,p['cloud']); c.ellipse(mx,my,11,11,p['moon'])
    if world==0:
        for x,y,w in [(239,20,8),(248,29,7),(238,32,6)]: c.rect(x,y,w,2,'#607f77')
    elif world==1:
        for yy in (23,27,32,36): c.rect(mx-11,yy,23,1,p['cloud'])
    else:
        c.ellipse(mx+5,my-4,10,10,p['sky'][1])
        for x,y in [(24,19),(112,32),(289,12)]:
            c.line(x-2,y,x+2,y,'#64748d'); c.line(x,y-2,x,y+2,'#64748d'); c.dot(x,y,'#8d9aab')
    for x,y,w in [(4,40,45),(87,18,36),(178,48,53),(278,58,47)]:
        c.rect(x,y,w,2,p['cloud']); c.rect(x+9,y-2,w//2,2,p['cloud'])
    if world==0:
        for base,amp,col in [(76,7,p['cloud']),(88,5,p['back'])]:
            for x in range(W):
                yy=base+round(amp*math.sin(x*math.tau/W*3)+2*math.sin(x*math.tau/W*7))
                c.rect(x,yy,1,H-yy,col)
        for x in range(8,319,23): c.rect(x,100+(x%3),12,1,p['haze'])
    elif world==1:
        for x in range(0,320,16):
            hh=rng.randrange(10,27); c.rect(x,91-hh,14,hh,p['back']); c.rect(x+3,87-hh,8,4,p['back'])
        c.rect(0,91,W,37,'#192338')
    else:
        c.poly([(0,91),(25,78),(46,83),(79,63),(108,82),(147,76),(185,87),(227,66),(260,80),(289,74),(320,91),(320,128),(0,128)],p['back'])
        c.poly([(0,99),(40,89),(71,94),(113,82),(155,95),(196,89),(237,97),(274,87),(320,99),(320,128),(0,128)],'#1a2941')
    return c

def willow(c,x,y,p,seed):
    rng=random.Random(seed)
    c.poly([(x-3,103),(x-1,y+12),(x+5,y+1),(x+7,y+2),(x+2,y+16),(x+2,103)],p['mid'])
    c.line(x,y+20,x-16,y+10,p['mid'],2); c.line(x+2,y+10,x+20,y+4,p['mid'],2)
    for xx in range(x-27,x+32,3):
        top=y+int(abs(xx-x)*0.23); end=top+rng.randrange(9,26)
        c.line(xx,top,xx,end,p['edge'])
        for yy in range(top,end,4): c.rect(xx-1,yy,2,2,p['mid'])
    c.line(x,y+29,x,100,p['edge'])

def marsh_mid():
    p=PALETTES[0]; c=Canvas()
    willow(c,53,39,p,1); willow(c,201,47,p,2); willow(c,294,60,p,3)
    for x,y in [(10,88),(104,83),(149,90),(260,86)]:
        c.poly([(x-19,103),(x-14,y+5),(x-5,y),(x+5,y+2),(x+16,103)],p['mid'])
        c.rect(x-6,y+1,8,1,p['edge'])
    for x,y in [(21,72),(111,67),(163,80),(237,73)]: c.dot(x,y,'#526d56')
    c.rect(0,103,320,1,p['mid'])
    return c

def city_mid():
    c=Canvas(); p=PALETTES[1]; rng=random.Random(46)
    buildings=[(8,27,63),(42,20,47),(70,37,34),(116,22,56),(148,31,22),(187,24,45),(218,41,38),(269,22,60),(297,14,72)]
    for x,w,y in buildings:
        c.rect(x,y,w,104-y,p['mid']); c.rect(x,y,w,2,p['edge']); c.rect(x+w-3,y+2,3,102-y,'#122133')
        c.rect(x+5,y-4,w-10,4,p['mid']); c.line(x+w//2,y-9,x+w//2,y-4,p['edge'])
        for yy in range(y+7,95,7):
            for xx in range(x+4,x+w-4,6):
                c.rect(xx,yy,2,2, '#355361' if rng.random()<0.47 else '#21374b')
    # Restrained cyan signage high in frame; none in hazard corridor.
    c.rect(152,33,14,8,'#213e4f'); c.rect(154,35,10,2,'#578995'); c.rect(154,38,6,1,'#385766')
    c.rect(77,48,2,15,'#39465e'); c.rect(79,49,4,1,'#4b4b66')
    c.rect(0,102,320,2,p['mid'])
    return c

def arch(c,x,y,w,h,p):
    # Masonry arcade, transparent opening: draw stones around the opening.
    for xx in (x,x+w-6):
        c.rect(xx,y+10,6,h-10,p['mid']); c.rect(xx,y+10,1,h-10,p['edge'])
        for yy in range(y+15,y+h,7): c.rect(xx,yy,6,1,'#101d31')
    for i in range(w):
        d=abs(i-(w-1)/2)/((w-1)/2)
        top=y+round(9*d*d)
        c.rect(x+i,top,1,5,p['edge']); c.rect(x+i,top+5,1,2,p['mid'])
    c.rect(x-2,y+h-3,10,3,p['mid']); c.rect(x+w-8,y+h-3,10,3,p['mid'])

def observatory_mid():
    c=Canvas(); p=PALETTES[2]
    arch(c,16,62,31,42,p); arch(c,57,68,25,36,p); arch(c,263,64,32,40,p)
    # Observatory silhouette with restrained metal ribs and open dome slit.
    c.ellipse(170,65,35,26,p['mid']); c.rect(133,65,75,39,p['mid'])
    c.line(135,64,205,64,p['edge'],2); c.rect(139,72,63,2,p['edge'])
    for xx in [140,151,190,201]: c.rect(xx,76,3,28,p['edge'])
    c.poly([(166,41),(175,40),(181,62),(173,62)],'#101d32')
    for xx in [149,160,183,194]: c.line(170,40,xx,62,p['edge'])
    c.rect(130,103,81,1,p['edge']); arch(c,163,80,16,24,p)
    # Broken column, sparse ivy on the left arcade.
    c.rect(105,78,7,26,p['mid']); c.rect(103,77,11,3,p['edge']); c.rect(106,71,5,6,p['mid'])
    for x,y in [(22,64),(23,68),(26,70),(27,75),(26,80),(274,69),(275,73)]: c.rect(x,y,2,3,'#2a4146')
    c.rect(0,103,320,1,p['mid'])
    return c

def ground(c,p,world):
    c.rect(0,104,320,24,p['dirt']); c.rect(0,104,320,2,p['rim']); c.rect(0,106,320,3,p['near'])
    rng=random.Random(340+world)
    for y in [109,116,123]:
        for x in range(-16,336,16):
            off=8 if y==116 else 0
            c.rect(x+off,y,15,5,p['stone']); c.rect(x+off,y,14,1,p['near'])
            if rng.random()<.5: c.rect(x+off+3,y+2,3,1,p['near'])
    # Tile edges are an identical quiet mortar column at x=0 and 319.
    for x in [0,319]:
        for y in range(109,128): c.dot(x,y,p['dirt'])

def marsh_near():
    c=Canvas(); p=PALETTES[0]; ground(c,p,0)
    # Low reeds, lily pads, roots: keep the centre lane quiet.
    for x,hh in [(19,14),(28,10),(94,8),(243,13),(253,18),(300,9)]:
        c.line(x,103,x-2,104-hh,p['edge']); c.line(x+1,103,x+5,108-hh,p['near'])
        if hh>12: c.rect(x-3,100-hh,3,5,'#3a4840')
    for x,y in [(47,100),(121,101),(212,99),(277,101)]:
        c.ellipse(x,y,8,2,'#28463f'); c.line(x,y,x+5,y-1,p['near']); c.dot(x-4,y-1,'#3b584b')
    for x,y in [(121,98),(277,98)]:
        c.poly([(x-3,y),(x-1,y-3),(x,y-1),(x+2,y-3),(x+4,y),(x,y+1)],'#49665f')
        c.dot(x,y,'#6c7b65')
    for x in [65,177]:
        c.poly([(x-9,104),(x-6,98),(x+1,96),(x+7,99),(x+10,104)],p['stone']); c.line(x-5,99,x+2,98,p['edge'])
    for x in range(5,320,11): c.rect(x,105+(x%2),3,1,p['edge'])
    return c

def city_near():
    c=Canvas(); p=PALETTES[1]; ground(c,p,1)
    # Railing and rooftop equipment are scenery only, never collision geometry.
    for a,b in [(5,70),(117,193),(251,314)]:
        c.line(a,96,b,96,p['edge']); c.line(a,98,b,98,p['near'])
        for x in range(a,b+1,13): c.rect(x,96,1,8,p['edge'])
    for x,y,w,h in [(78,92,25,12),(211,89,28,15)]:
        c.rect(x,y,w,h,p['stone']); c.rect(x,y,w,2,p['edge']); c.rect(x+2,y+3,w-4,h-4,p['near'])
        for yy in range(y+4,y+h-1,3): c.rect(x+4,yy,w-8,1,p['edge'])
        c.dot(x+1,y+2,'#445262'); c.dot(x+w-2,y+2,'#445262')
    c.rect(151,87,3,17,p['near']); c.line(147,86,159,86,p['edge']); c.line(153,79,153,87,p['edge'])
    for x in range(8,320,32): c.rect(x,105,6,1,'#354758')
    return c

def observatory_near():
    c=Canvas(); p=PALETTES[2]; ground(c,p,2)
    for x,y,w,h in [(15,98,17,6),(43,94,12,10),(97,100,20,4),(220,95,15,9),(281,99,23,5)]:
        c.rect(x,y,w,h,p['stone']); c.rect(x,y,w,1,p['edge']); c.rect(x,y,1,h,p['edge']); c.line(x+w-4,y+1,x+w-6,y+4,p['near'])
    # Small armillary dial; subdued brass, not hazard gold.
    c.rect(164,99,14,5,p['stone']); c.rect(170,86,2,13,p['edge'])
    c.ellipse(171,85,8,8,'#3e4548'); c.ellipse(171,85,6,6,(0,0,0,0))
    c.line(164,81,178,89,'#4e5050'); c.line(168,77,174,93,'#4e5050')
    c.line(161,104,182,104,p['rim'])
    for x,y in [(47,95),(49,98),(232,98),(234,101),(286,101)]: c.rect(x,y,2,2,'#2c4145')
    return c

def svg_source(cells):
    # Horizontal pixel runs keep SVG compact, retain exact integer raster boundaries.
    out=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="384" viewBox="0 0 960 384" shape-rendering="crispEdges">','<title>PEPE RUN — original parallax atlas</title>']
    for row,name in enumerate(['lily-marsh','neon-rooftops','ruined-observatory']):
        for col,layer in enumerate(['far','mid','near']):
            c=cells[row][col]; out.append(f'<g id="{name}-{layer}" transform="translate({col*320} {row*128})">')
            for y in range(H):
                x=0
                while x<W:
                    color=c.pixel(x,y); end=x+1
                    while end<W and c.pixel(end,y)==color: end+=1
                    if color[3]: out.append(f'<path fill="#{bytes(color[:3]).hex()}" d="M{x} {y}h{end-x}v1H{x}z"/>')
                    x=end
            out.append('</g>')
    out.append('</svg>'); (ROOT/'backgrounds.source.svg').write_text('\n'.join(out)+'\n')

def main():
    cells=[[sky(0),marsh_mid(),marsh_near()],[sky(1),city_mid(),city_near()],[sky(2),observatory_mid(),observatory_near()]]
    # Matched boundary columns, with x-wrapped drawing: no alpha or color step at joins.
    for layers in cells:
        for c in layers:
            play_area_grade(c)
            for y in range(H): c.dot(319,y,c.pixel(0,y))
    atlas=Canvas(960,384); preview=Canvas(640,384)
    for row,layers in enumerate(cells):
        for col,c in enumerate(layers): atlas.paste(c,col*320,row*128)
        comp=Canvas()
        for c in layers: comp.paste(c,0,0)
        preview.paste(comp,0,row*128); preview.paste(comp,320,row*128)
    png(atlas,ROOT/'backgrounds.png'); png(preview,ROOT/'preview.png',3); svg_source(cells)
    review=Canvas(640,384)
    for row,layers in enumerate(cells):
        for repeat,phase in enumerate([0,137]):
            for y in range(H):
                for x in range(W):
                    color=(0,0,0,0)
                    for c,ratio in zip(layers,[.12,.38,.72]):
                        candidate=c.pixel((x+round(phase*ratio))%W,y)
                        if candidate[3]: color=candidate
                    review.dot(repeat*320+x,row*128+y,color)
            ox=repeat*320; oy=row*128
            # Readability proxies only: not the game's supplied sprites.
            review.rect(ox+68,oy+94,17,9,'#061018')
            review.rect(ox+70,oy+92,5,4,'#061018'); review.rect(ox+78,oy+92,5,4,'#061018')
            review.rect(ox+70,oy+95,13,6,'#79df62')
            review.rect(ox+71,oy+93,3,4,'#b6ed8b'); review.rect(ox+79,oy+93,3,4,'#b6ed8b')
            review.dot(ox+73,oy+94,'#061018'); review.dot(ox+81,oy+94,'#061018')
            review.line(ox+74,oy+99,ox+80,oy+99,'#27552d')
            review.rect(ox+67,oy+101,7,2,'#79df62'); review.rect(ox+79,oy+101,7,2,'#79df62')
            review.poly([(ox+151,oy+87),(ox+158,oy+95),(ox+151,oy+103),(ox+144,oy+95)],'#061018')
            review.poly([(ox+151,oy+90),(ox+155,oy+95),(ox+151,oy+100),(ox+147,oy+95)],'#ffd05a')
            review.poly([(ox+227,oy+103),(ox+234,oy+88),(ox+242,oy+103)],'#061018')
            review.poly([(ox+230,oy+101),(ox+234,oy+92),(ox+239,oy+101)],'#ad79ff')
    png(review,ROOT/'readability-preview.png',3)
    worlds=[]
    for row,(name,distance) in enumerate(zip(['Lily Marsh','Neon Rooftops','Ruined Observatory'],[0,400,1000])):
        layers=[]
        for col,(name_layer,ratio) in enumerate(zip(['far','mid','near'],[.12,.38,.72])):
            layers.append(dict(id=name_layer,rect=dict(x=col*320,y=row*128,width=320,height=128),parallax=ratio,alpha='opaque' if col==0 else 'binary transparent',repeatX=True))
        worlds.append(dict(name=name,suggestedStartMeters=distance,layers=layers))
    data=dict(schemaVersion=1,atlas='backgrounds.png',width=960,height=384,format='PNG RGBA8',cellWidth=320,cellHeight=128,groundY=104,coordinates='top-left; rectangles use exclusive right and bottom',sampling='nearest; no mipmaps; extrude tiles if packing elsewhere',transition=dict(type='visual-only',physicsChanges=False,policy='blend corresponding layers of adjacent worlds; retain scroll phase and groundY; distances are suggestions, not collision triggers'),scroll='screenX = worldX - cameraX * parallax; wrap each 320px cell independently',worlds=worlds)
    (ROOT/'backgrounds.json').write_text(json.dumps(data,indent=2)+'\n')
    print('Built backgrounds.png (960x384), preview.png (1920x1152), SVG source and cell map.')

if __name__=='__main__': main()
