# Usage: python scripts/supp_find_star092304.py <dir with PP-OCRv6 small_det_inference.onnx>
# Needs data/00_raw/vn_bbox_star092304/boxes.json (all YOLO boxes: [image, class, x, y, w, h]).
# Find supplementary plates below annotated main signs in the star092304 detector dataset.
# A plate = text boxes (PP-OCRv6 small det) in the region under the sign, not inside another annotated sign box.
import json, os, sys, csv, cv2, numpy as np, onnxruntime as ort
D=sys.argv[1]; R='data/00_raw/vn_bbox_star092304'; OUT='data/supp_mining'
os.makedirs(OUT+'/crops',exist_ok=True)
det=ort.InferenceSession(f'{D}/small_det_inference.onnx')
def detect(img):
    h,w=img.shape[:2]; H,W=max(32,int(round(h/32))*32),max(32,int(round(w/32))*32)
    x=cv2.resize(img,(W,H)).astype(np.float32)/255.
    x=((x-[0.485,0.456,0.406])/[0.229,0.224,0.225]).transpose(2,0,1)[None].astype(np.float32)
    prob=det.run(None,{'x':x})[0][0,0]
    cnts,_=cv2.findContours((prob>0.3).astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE); out=[]
    for c in cnts:
        if cv2.contourArea(c)<20: continue
        x0,y0,bw,bh=cv2.boundingRect(c)
        if prob[y0:y0+bh,x0:x0+bw].mean()<0.4: continue
        out.append([x0*w/W,y0*h/H,(x0+bw)*w/W,(y0+bh)*h/H])
    return out
boxes=json.load(open(R+'/boxes.json'))
by={}
for ip,c,x,y,w,h in boxes:
    if ip: by.setdefault(ip,[]).append((c,x,y,w,h))
rows=[]; n=0
for k,(ip,bl) in enumerate(sorted(by.items())):
    im=None
    for c,x,y,w,h in bl:
        if w*640<30: continue
        if im is None: im=cv2.imread(ip); H,W=im.shape[:2]
        sx1,sy1,sx2,sy2=(x-w/2)*W,(y-h/2)*H,(x+w/2)*W,(y+h/2)*H; sw,sh=sx2-sx1,sy2-sy1
        rx1,ry1,rx2,ry2=int(max(0,sx1-0.4*sw)),int(max(0,sy2-0.05*sh)),int(min(W,sx2+0.4*sw)),int(min(H,sy2+1.6*sh))
        if ry2-ry1<8 or rx2-rx1<8: continue
        reg=im[ry1:ry2,rx1:rx2]; s=3.0
        tb=[[a/s+rx1,b/s+ry1,cc/s+rx1,d/s+ry1] for a,b,cc,d in detect(cv2.resize(reg,None,fx=s,fy=s))]
        others=[((xx-ww/2)*W,(yy-hh/2)*H,(xx+ww/2)*W,(yy+hh/2)*H) for cc,xx,yy,ww,hh in bl if (xx,yy)!=(x,y)]
        def inside(b): 
            cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2
            return any(o[0]<=cx<=o[2] and o[1]<=cy<=o[3] for o in others+[(sx1,sy1,sx2,sy2)])
        tb=[b for b in tb if not inside(b) and b[1]>=sy2-0.1*sh]
        if not tb: continue
        px1,py1=min(b[0] for b in tb),min(b[1] for b in tb); px2,py2=max(b[2] for b in tb),max(b[3] for b in tb)
        cx1,cy1,cx2,cy2=int(max(0,min(sx1,px1)-4)),int(max(0,sy1-4)),int(min(W,max(sx2,px2)+4)),int(min(H,py2+4))
        name=f'{n:05d}.png'; cv2.imwrite(f'{OUT}/crops/{name}',im[cy1:cy2,cx1:cx2])
        rows.append({'id':f'{n:05d}','image':ip.split('dataset/')[-1],'sign_class':c,'sign_box':[round(v) for v in (sx1,sy1,sx2,sy2)],
                     'plate_box':[round(v) for v in (px1,py1,px2,py2)],'n_text':len(tb),'sign_w':round(sw)})
        n+=1
    if k%500==0: print(k,len(by),n,flush=True)
json.dump(rows,open(OUT+'/candidates.json','w'),indent=0)
print('candidates',n)
