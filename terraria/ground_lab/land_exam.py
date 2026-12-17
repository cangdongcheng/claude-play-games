"""The exam of ../land.py on film pictures: the same questions asked to the reader's grid and to the true world."""
from data import *
import land as L
wr=lambda a:(a+.5)%1-.5
def feet(n):
    X,Y=r[n][:2]; i=int(np.floor(X+60)); col=truth(np.array([i]),np.arange(int(Y+30),int(Y+45)))[:,0]; h=np.nonzero(np.isin(col,(1,2)))[0]; return int(Y+30)+h[0]-(Y+L.ME[1]) if len(h) else np.nan
def job(n):
    im=Image.open(D+'frames/'+n).convert('RGB'); e=G.Ground(); X,Y=r[n][:2]; t=time.time(); g,_=e.read(im,near=(60-L.WIDE,L.ME[1]-L.UP,60+L.WIDE,L.ME[1]+L.DOWN)); t=time.time()-t; fx,fy=e.at; ny,nx=g.shape
    ii=np.round(X+fx-wr(fx+X)).astype(int)+np.arange(nx); jj=np.round(Y+fy-wr(fy+Y)).astype(int)+np.arange(ny); y=truth(ii,jj); rng=np.random.default_rng(0); w_=[]
    for _ in range(40):
        a,d=rng.uniform(0,2*np.pi),rng.uniform(4,28); dx,dy=d*np.cos(a),d*np.sin(a)*.6; rr,cc=int(L.ME[1]+dy-fy),int(60+dx-fx)
        if 0<=rr<ny and 0<=cc<nx and y[rr,cc]==0 and g[rr,cc]!=G.DARK: w_.append((L.wall(y,(fx,fy),dx,dy)>=2,L.wall(g,(fx,fy),dx,dy)>=2))
    f=feet(n); on=abs(f-L.FEET)<.45
    return n,f,on,[(L.walk(y,(fx,fy),s)[0],L.walk(g,(fx,fy),s,e.doubt)[0]) for s in (-1,1)],w_,t
if __name__=='__main__':
    names=[a for a in good if a.startswith(('08','10','fast_02'))]
    with ThreadPoolExecutor(4) as e: v=list(e.map(job,names))
    f=np.array([a[1] for a in v]); print('floor below my middle, tiles:',np.histogram(f[np.isfinite(f)],np.arange(-.5,5,.25))[0]); print('on the ground',sum(a[2] for a in v),'of',len(v))
    q=[(a[0],s,p) for a in v if a[2] for s,p in zip('LR',a[3])]; hit=[x for x in q if x[2][0] is not None and x[2][1] is not None and abs(x[2][0]-x[2][1])<=1.5]
    real=[x for x in q if x[2][0] is not None]; say=[x for x in q if x[2][1] is not None]; near=[x for x in real if x[2][0]<=10]; print('within 10 tiles:',len(near),'found',sum(x in hit for x in near)); print('true holes',len(real),'| found',len(hit),'| reported',len(say),'| looks',len(q))
    print('missed',[(x[0],x[1],round(x[2][0],1),x[2][1]) for x in near if x not in hit]); print('invented',[(x[0],x[1],round(x[2][1],1),x[2][0]) for x in say if x not in hit][:12])
    w_=np.array([x for a in v for x in a[4]]); print('lines',len(w_),'| behind a wall',w_[:,0].sum(),'found',(w_[:,0]&w_[:,1]).sum(),'| free',(~w_[:,0]).sum(),'wrongly called blocked',(~w_[:,0]&w_[:,1]).sum()); print('seconds',np.median([a[5] for a in v]).round(3))
    if len(sys.argv)>1:                                          # draw the missed ones: true grid lines beside what I read
        from PIL import ImageDraw
        m=[x for x in near if x not in hit and x[2][0]!=2.4]; seen_=[]; [seen_.append(x) for x in m if all(abs(int(x[0][-8:-4])-int(z_[0][-8:-4]))>60 or x[0][:2]!=z_[0][:2] for z_ in seen_)]; sh=Image.new('RGB',(1500,1000))
        for i_,x in enumerate(seen_[:6]):
            im=Image.open(D+'frames/'+x[0]).convert('RGB'); e=G.Ground(); g,_=e.read(im); a=Image.fromarray(np.clip(np.asarray(im).astype(int)*1.8,0,255).astype(np.uint8)); d=ImageDraw.Draw(a); s_=im.size[0]/120
            for rr,cc in zip(*np.nonzero(g!=0)):
                p=((cc+e.at[0])*s_,(rr+e.at[1])*s_); d.rectangle((*p,p[0]+s_-2,p[1]+s_-2),outline={1:(40,255,90),2:(255,150,0),3:(60,160,255),4:(90,90,90)}[int(g[rr,cc])])
            a=a.crop((500,290,780,580)).resize((500,500)); ImageDraw.Draw(a).text((8,8),f'{x[0]} {x[1]} true {x[2][0]:.1f} read {x[2][1]}',fill=(255,255,0)); sh.paste(a,(500*(i_%3),500*(i_//3)))
        sh.save(sys.argv[1])
