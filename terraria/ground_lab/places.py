import numpy as np, glob, sys, time, os, json
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
D='E:/Claude Play Games/ground/'; w=np.load(D+'world.npz'); k,wa,wet,dr=w['kind'],w['wall'],w['wet'],w['drink'].astype(int)
H=k.shape[1]; yy=np.arange(H)[None,:]
surf=360
code=np.where(k>=0,k+1000,np.where(wet>100,3000+dr,np.where(wa>0,wa.astype(int)+5000,np.where(yy<surf,9000,9001))))
u,inv=np.unique(code,return_inverse=True); inv=inv.reshape(code.shape); S=2/3
X0,Y0,X1,Y1=1092,66,1238,204; CX,CY=1166.6,140.7       # inner part of the minimap and its middle, film pixels
def mini(f): return np.asarray(Image.open(f).crop((X0,Y0,X1,Y1))).astype(float)
def tiles_of(px,py):      # world tile under every minimap pixel when I stand at px,py
    x=np.floor(px+(np.arange(X0,X1)+.5-CX)/S).astype(int); y=np.floor(py+(np.arange(Y0,Y1)+.5-CY)/S).astype(int)
    return np.clip(x,0,k.shape[0]-1),np.clip(y,0,H-1)
SUM=np.zeros((len(u),3)); N=np.zeros(len(u))
def learn(m,px,py):
    x,y=tiles_of(px,py); c=inv[np.ix_(x,y)].T; b=m.sum(2); ok=b>60
    q=m[ok]/b[ok][:,None]; np.add.at(SUM,c[ok],q); np.add.at(N,c[ok],1)
def field():
    base=SUM.sum(0)/N.sum(); col=(SUM+base*8)/(N+8)[:,None]; g=col[inv]                      # x,y,3 colours without brightness
    n,h=int(k.shape[0]*S),int(H*S); im=[np.asarray(Image.fromarray(g[:,:,c].astype(np.float32).T).resize((n,h),Image.BOX)) for c in range(3)]
    return np.stack(im,2)
def prepare(W):
    h,n=W.shape[:2]; return W,np.stack([np.conj(np.fft.rfft2(W[:,:,c])) for c in range(3)]),np.conj(np.fft.rfft2((W**2).sum(2)))
def find(m,F):
    W,f1,f2=F; h,n=W.shape[:2]; b=m.sum(2); ok=(b>60).astype(float); q=m/np.maximum(b,1)[:,:,None]*ok[:,:,None]; a=np.fft.rfft2
    if ok.sum()<600: return None
    pad=lambda z:a(z,(h,n)); e=np.fft.irfft2(np.conj(-2*sum(pad(q[:,:,c])*f1[c] for c in range(3))+pad(ok)*f2),(h,n))
    e=(e+(q**2).sum())/ok.sum(); e=e[:h-m.shape[0],:n-m.shape[1]]; j,i=np.unravel_index(int(e.argmin()),e.shape); v=e[j,i]
    z=e.copy(); z[max(0,j-9):j+10,max(0,i-9):i+10]=9; return (i+CX-X0)/S,(j+CY-Y0)/S,float(v),float(z.min())
if __name__=='__main__':
    files=sorted(glob.glob(D+'frames/*.jpg')); a=[f for f in files if 'fast_02_0653' in f][0]; m=mini(a)
    learn(m,2122.6,297.5); 
    known={a:(2122.6,297.5)}
    for rnd in range(5):
        LIM=(.8,.8,.82,.85,.85)[rnd]; F=prepare(field()); t=time.time(); use=files[rnd::12] if rnd<4 else files
        with ThreadPoolExecutor(8) as e: r=list(e.map(lambda f:find(mini(f),F),use))
        good=[(f,q) for f,q in zip(use,r) if q and q[2]<LIM*q[3]]
        print(rnd,'good',len(good),'of',len(use),round(time.time()-t),'s',[ (os.path.basename(f)[:-4],round(q[0]),round(q[1]),round(q[2],5),round(q[3],5)) for f,q in good[-4:]],flush=True)
        if rnd<4:
            SUM[:]=0;N[:]=0; learn(m,2122.6,297.5)
            for f,q in good: learn(mini(f),q[0],q[1])
    json.dump({os.path.basename(f):q for f,q in zip(files,r) if q},open(D+'places.json','w'))
    q=np.array([x for x in r if x]); print(np.percentile(q[:,2],[5,25,50,75,95]),np.percentile(q[:,2]/q[:,3],[5,25,50,75,95]))
