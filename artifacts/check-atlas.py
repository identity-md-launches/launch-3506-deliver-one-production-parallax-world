#!/usr/bin/env python3
"""Independent PNG-byte validation and conservative all-phase palette contrast check.
Run from anywhere: python3 artifacts/check-atlas.py. Standard library only.
Writes checks.json, fails with a nonzero exit code if a structural check fails.
"""
from pathlib import Path
import struct, zlib, json, hashlib, xml.etree.ElementTree as ET, re
ROOT=Path(__file__).resolve().parent

def read_png(path):
    b=path.read_bytes(); assert b[:8]==b'\x89PNG\r\n\x1a\n'; pos=8; chunks=[]; packed=b''
    while pos<len(b):
        n=struct.unpack('>I',b[pos:pos+4])[0]; t=b[pos+4:pos+8]; d=b[pos+8:pos+8+n]
        assert struct.unpack('>I',b[pos+8+n:pos+12+n])[0]==zlib.crc32(t+d)&0xffffffff, (path,t,'CRC')
        if t==b'IHDR': w,h,depth,color,comp,filt,interlace=struct.unpack('>IIBBBBB',d)
        if t==b'IDAT': packed+=d
        pos+=n+12
        if t==b'IEND': break
    assert (depth,color,comp,filt,interlace)==(8,6,0,0,0)
    raw=zlib.decompress(packed); stride=w*4; assert len(raw)==(stride+1)*h
    rows=[]; prev=bytearray(stride)
    for y in range(h):
        f=raw[y*(stride+1)]; scan=bytearray(raw[y*(stride+1)+1:(y+1)*(stride+1)])
        for i in range(stride):
            a=scan[i-4] if i>=4 else 0; bb=prev[i]; c=prev[i-4] if i>=4 else 0
            if f==1: scan[i]=(scan[i]+a)&255
            elif f==2: scan[i]=(scan[i]+bb)&255
            elif f==3: scan[i]=(scan[i]+((a+bb)//2))&255
            elif f==4:
                p=a+bb-c; ds=[abs(p-a),abs(p-bb),abs(p-c)]; pred=[a,bb,c][ds.index(min(ds))]
                scan[i]=(scan[i]+pred)&255
            else: assert f==0
        rows.append([tuple(scan[x:x+4]) for x in range(0,stride,4)]); prev=scan
    return w,h,rows

def luminance(rgb):
    def linear(v):
        v=v/255
        return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4
    return sum(a*linear(v) for a,v in zip([.2126,.7152,.0722],rgb[:3]))

def main():
    w,h,p=read_png(ROOT/'backgrounds.png'); assert (w,h)==(960,384)
    m=json.loads((ROOT/'backgrounds.json').read_text()); assert (m['width'],m['height'],m['groundY'])==(960,384,104)
    assert m['transition']['physicsChanges'] is False
    results=[]; colors={'frogGreen':'#79df62','hazardGold':'#ffd05a','hazardViolet':'#ad79ff'}; contrasts=[]
    for row,world in enumerate(m['worlds']):
        assert world['suggestedStartMeters']==[0,400,1000][row]
        for col,layer in enumerate(world['layers']):
            assert layer['rect']==dict(x=col*320,y=row*128,width=320,height=128)
            assert layer['parallax']==[.12,.38,.72][col]
            c=[line[col*320:(col+1)*320] for line in p[row*128:(row+1)*128]]
            alphas={pixel[3] for line in c for pixel in line}
            assert alphas <= {0,255}, 'No semitransparent or antialiased pixels'
            assert all(line[0]==line[-1] for line in c), ('horizontal boundary',row,col)
            if col==0: assert alphas=={255}, 'Far sky must be opaque'
            else:
                assert 0 in alphas, 'Overlay must have transparency'
                assert all(px[:3]==(0,0,0) for line in c for px in line if px[3]==0), 'Clean transparent RGB'
            if col==1: assert all(px[3]==0 for line in c[104:] for px in line), 'Empty mid below ground'
            if col==2: assert all(px[3]==255 for line in c[104:] for px in line), 'Continuous near ground'
            results.append(dict(world=world['name'],layer=layer['id'],horizontalBoundaryExact=True,alphaValues=sorted(alphas),groundCheck='pass'))
        # At every y, any visible pixel belongs to one of these three layer palettes.
        # Therefore the worst ratio over their union bounds all independent x scroll phases.
        bands={}
        for band,lo,hi in [('lowerPlayArea',80,103),('jumpCorridor',64,103),('wholeCell',0,127)]:
            pixels=[px for line in p[row*128+lo:row*128+hi+1] for px in line if px[3]]
            values=[luminance(px) for px in pixels]
            ratios={}
            for name,hexcolor in colors.items():
                fg=luminance(bytes.fromhex(hexcolor[1:])); ratios[name]=round(min((max(fg,bg)+.05)/(min(fg,bg)+.05) for bg in values),3)
            bands[band]=dict(yInclusive=[lo,hi],minimumContrast=ratios)
        contrasts.append(dict(world=world['name'],bands=bands))
    # SVG's integer run shapes must reproduce the atlas pixel-for-pixel.
    root=ET.parse(ROOT/'backgrounds.source.svg').getroot(); reconstructed=[[(0,0,0,0)]*960 for _ in range(384)]
    groups=list(root.findall('{http://www.w3.org/2000/svg}g')); assert len(groups)==9
    for g in groups:
        ox,oy=map(int,re.fullmatch(r'translate\((\d+) (\d+)\)',g.attrib['transform']).groups())
        for path in g:
            x,y,length,end=map(int,re.fullmatch(r'M(\d+) (\d+)h(\d+)v1H(\d+)z',path.attrib['d']).groups()); assert x==end
            color=tuple(bytes.fromhex(path.attrib['fill'][1:]))+(255,)
            reconstructed[oy+y][ox+x:ox+x+length]=[color]*length
    assert reconstructed==p, 'SVG and PNG disagree'
    for name in ['preview.png','readability-preview.png']:
        pw,ph,pp=read_png(ROOT/name); assert (pw,ph)==(1920,1152)
        assert all(px[3]==255 for line in pp for px in line)
        if name=='preview.png':
            for y in range(384):
                row=y//128; cy=y%128
                for x in range(640):
                    cx=x%320; expected=p[row*128+cy][cx]
                    for col in [1,2]:
                        candidate=p[row*128+cy][col*320+cx]
                        if candidate[3]: expected=candidate
                    assert all(pp[y*3+dy][x*3+dx]==expected for dy in range(3) for dx in range(3)), 'Exact nearest-neighbor composite'
    ref=ROOT/'reference/backgrounds.png'
    assert hashlib.sha256(ref.read_bytes()).hexdigest()=='d24147eec6cf88190af0e4a84bae74409ad440e32b1786a0cf8ef5a447a23a69'
    report=dict(status='pass',atlas=dict(width=w,height=h,format='PNG RGBA8',cells=9),cells=results,svgEqualsPng=True,previews=dict(width=1920,height=1152,format='PNG RGBA8',nearestNeighborScale=3,repeatCount=2),referenceHashVerified=True,contrast=dict(method='WCAG relative luminance of solid proxy fills versus union of all opaque layer colors in each vertical band; conservative across horizontal phases; not sprite recognition certification',proxyColors=colors,worlds=contrasts),limitations=['Real game sprites and animation were not provided; runtime readability and transitions need game-owner visual review.','Boundary equality and a repeated composite do not certify every possible scrolling appearance.','Whole-cell contrast includes bright moons; lower gameplay area is intentionally darker.'])
    (ROOT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__': main()
