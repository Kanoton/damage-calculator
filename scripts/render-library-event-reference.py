"""Render reviewed library spawns using original map, frame and ProfilePhoto assets.
No map tiles, paths, game mechanics or CSVs are changed by this renderer.
"""
from pathlib import Path
import json,hashlib,math
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];REPO=ROOT;OUT=ROOT/'images/MapEvent/Library_ProfilePhoto'
source=ROOT/'docs/map-event-output/anomalous-library'
obs=json.loads((source/'observations-20261208.json').read_text())
profiles={'M0116':'1067','M0117':'1068','M0025':'1023','M0118':'1069','M0119':'1070','M0024':'1022','M0125':'1076'}
centers={1:[[590,370],[908,190],[480,166],[230,915],[980,930]],4:[[220,180],[980,410],[230,550],[960,590]],7:[[480,65],[690,65],[230,930],[980,940]],10:[[590,370],[200,915],[980,940]]}
# This is the current reviewed geometry, not a new game-state detection algorithm.
nodes={48:[48,156,264,913,1021,1130],156:[48,372,805,1130],264:[48,372,481,589,697,805,1130],372:[48,372,805,1130],480:[48,372,805,1130],588:[48,372,805,1130],697:[156,372,805,1021],805:[264,372,805,913],913:[372,805],1021:[481,589,697]}
paths=[[(48,48),(156,48),(264,48),(372,156),(372,264),(372,372),(372,480),(372,588),(372,697),(372,805),(372,913),(481,1021),(589,1021),(697,1021),(805,913),(805,805),(805,697),(805,588),(805,480),(805,372),(805,264),(805,156),(913,48),(1021,48),(1130,48),(1130,156),(1130,264),(1130,372),(1130,480),(1130,588),(1021,697),(913,805),(805,805)],[(48,48),(48,156),(48,264),(48,372),(48,480),(48,588),(156,697),(264,805),(372,805)],[(372,264),(481,264),(589,264),(697,264),(805,264)]]
font_path='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';bold_path='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
font=ImageFont.truetype(font_path,20);bold=ImageFont.truetype(bold_path,24)
OUT.mkdir(parents=True,exist_ok=True)
assetrows=[]
for id,n in profiles.items():
 name=f'UT_Hero_ProfilePhoto_{n}.png';p=REPO/'images/UT_Hero_ProfilePhoto'/name
 assetrows.append(dict(monster_id=id,asset='images/UT_Hero_ProfilePhoto/'+name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),status='既存対応表を参照、絵柄を目視確認'))
# All seven monster ProfilePhoto assets are now available.
layout=[];counts={}
for ev in obs['events']:
 if not ev.get('positions'):continue
 progress=ev['progress'];base=Image.open(REPO/obs['base_image']).convert('RGBA')
 frame=Image.open(REPO/'images/MapEvent/assets/green_frame.png').convert('RGBA')
 for px,py in ev['positions']:base.alpha_composite(frame,(px-frame.width//2,py-frame.height//2))
 iconrows=[]
 for n,(p,c) in enumerate(zip(ev['spawn_assignments'],centers[progress]),1):
  id=p['id'];asset=next(a['asset'] for a in assetrows if a['monster_id']==id)
  im=Image.open(REPO/asset).convert('RGBA');im=im.crop(im.getbbox());im.thumbnail((112,112),Image.Resampling.LANCZOS)
  x=round(c[0]-im.width/2);y=round(c[1]-im.height/2);box=[x,y,x+im.width,y+im.height]
  assert x>=0 and y>=0 and box[2]<=base.width and box[3]<=base.height
  # Keep every icon away from all tiles and thick connection lines.
  for ty,xs in nodes.items():
   for tx in xs:
    assert box[2]<=tx-43 or box[0]>=tx+43 or box[3]<=ty-43 or box[1]>=ty+43,(progress,id,'tile collision',(tx,ty),box)
  line_mask=Image.new('L',base.size);ld=ImageDraw.Draw(line_mask)
  for path in paths:ld.line(path,fill=255,width=8)
  assert not line_mask.crop(box).getbbox(),(progress,id,'path collision',box)
  for old in iconrows:
   q=old['box'];assert box[2]<=q[0] or q[2]<=box[0] or box[3]<=q[1] or q[3]<=box[1],(progress,'icon overlap')
  cx,cy=c;px,py=p['xy'];dx=cx-px;dy=cy-py;dist=math.hypot(dx,dy);ux,uy=dx/dist,dy/dist
  extent=min((im.width/2)/abs(ux) if ux else 1e9,(im.height/2)/abs(uy) if uy else 1e9)
  leader=None
  if dist>52+extent+3:leader=[(px+ux*50,py+uy*50),(cx-ux*(extent+2),cy-uy*(extent+2))]
  iconrows.append(dict(number=n,monster_id=id,name=p['label'],spawn=p['xy'],center=c,box=box,asset=asset,pending=not bool(asset),leader=leader,image=im))
 # The compact title stays inside the empty central area.
 for review in [False]:
  canvas=base.copy();d=ImageDraw.Draw(canvas)
  for row in iconrows:
   if row['leader']:d.line(row['leader'],fill='#34875b',width=3)
  for row in iconrows:
   x,y,x1,y1=row['box'];canvas.alpha_composite(row['image'],(x,y))
   if review:
    d=ImageDraw.Draw(canvas);cx=x1-13;cy=y1-13;d.ellipse((cx-12,cy-12,cx+12,cy+12),fill='#246c48',outline='white',width=2)
    d.text((cx,cy-1),str(row['number']),font=ImageFont.truetype(bold_path,17),anchor='mm',fill='white')
  d=ImageDraw.Draw(canvas)
  # Title and legend remain within the empty central region.
  rows=len(iconrows) if review else 0;bottom=524+rows*32+(40 if any(r['pending'] for r in iconrows) else 0)
  d.rounded_rectangle((430,441,750,bottom),radius=10,fill=(255,255,255,247),outline='#34875b',width=2)
  d.text((590,453),f'進捗{progress}｜異変図書館',font=bold,anchor='mt',fill='#183d2b');d.text((590,490),'緑枠：出現マス',font=font,anchor='mt',fill='#183d2b')
  if review:
   for i,row in enumerate(iconrows):d.text((445,526+i*32),f"{row['number']}  {row['name']}",font=font,fill='#70448b' if row['pending'] else '#183d2b')
  if any(r['pending'] for r in iconrows):d.text((590,bottom-32),'トレンディ：画像素材待ち',font=ImageFont.truetype(font_path,18),anchor='mt',fill='#70448b')
  filename=f'Library_Event_{progress:02}_ProfilePhoto.png';canvas.save(OUT/filename)
 for r in iconrows:
  r.pop('image');r['progress']=progress;layout.append(r)
 counts[str(progress)]=dict(total=len(iconrows),profiles=sum(not r['pending'] for r in iconrows),pending=sum(r['pending'] for r in iconrows))
(source/'profile-layout.json').write_text(json.dumps(dict(source_commit=obs['source_commit'],assets=assetrows,counts=counts,placements=layout),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(counts,ensure_ascii=False))
