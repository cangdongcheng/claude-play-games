"""The exam of ../ground.py: whole pictures in, nothing else; only visible tiles in places kept out of the training count."""
from data import *
eye=G.Ground(); wr=lambda a:(a+.5)%1-.5
def job(n):
    im=Image.open(D+'frames/'+n).convert('RGB'); e=G.Ground(); X,Y=r[n][:2]; grid,_=e.read(im); fx,fy=e.at; ny,nx=grid.shape
    ii=np.round(X+fx-wr(fx+X)).astype(int)+np.arange(nx); jj=np.round(Y+fy-wr(fy+Y)).astype(int)+np.arange(ny); y=truth(ii,jj); ok=(grid!=G.DARK)&~built(n,ii,jj)&block(ii,jj)
    sky=np.asarray(im)[130:200,420:900].mean(); return 2 if Y>340 else 0 if sky>75 else 1,np.bincount(y[ok]*5+grid[ok],minlength=20)
names=[a for a in good if a.startswith(('08','10','fast_02'))]                # the grid finder never saw these films
with ThreadPoolExecutor(8) as e: v=list(e.map(job,names))
tot=0
for c,nm in enumerate(('day','night','cave')):
    q=sum(b for a,b in v if a==c).reshape(4,5); tot=tot+q; print(f"{nm:6}{sum(a==c for a,_ in v):4} pictures {q.sum():7} tiles  right {np.trace(q)/q.sum():.4f}")
print('all',round(np.trace(tot)/tot.sum(),4)); print('truth down, read across (empty solid platform water):'); print(tot[:,:4]); print('found',(tot.diagonal()/tot.sum(1)).round(3),'right when said',(tot.diagonal()/tot[:,:4].sum(0)).round(3))
im=np.asarray(Image.open(D+'frames/'+names[0]).convert('RGB').resize((1920,1080))); t=time.time(); [eye.read(im) for _ in range(10)]; print('seconds per picture',round((time.time()-t)/10,3))
