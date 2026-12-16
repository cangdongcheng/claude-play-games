import os, sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from data import *
M,Q=12,20                                  # points per tile, patch width in points
def patches(im,ox,oy,n,rng):               # ox,oy: offset of the cutting raster in tiles; patches start on this raster. one per tile cell
    s=im.size[0]/G.ACROSS; nx,ny=117,64; a=np.asarray(im.resize((nx*M,ny*M),Image.BOX if s>=M else Image.BILINEAR,box=(ox*s,oy*s,(ox+nx)*s,(oy+ny)*s))).astype(np.float32)
    l=np.log2(a.sum(2)+12); col=np.log2(a+6); R,C=np.mgrid[3:ny-3,2:nx-3]; R=R.ravel();C=C.ravel(); X,Y=C+ox,R+oy
    ok=~((Y<6)&(X<34))&~((Y<24)&(X>98))&~((abs(Y-33)<4)&(abs(X-59)<3)); R,C=R[ok],C[ok]
    v=np.lib.stride_tricks.sliding_window_view(l,(Q,Q))[R*M,C*M]; m=v.mean((1,2)); sd=v.std((1,2)); w_=sd*(m>5.0); 
    if n and len(R)>n: p=np.argsort(-(np.minimum(w_,.8)+rng.random(len(w_))*.5)*(w_>.08))[:n]
    else: p=np.arange(len(R))
    p=p[w_[p]>.08]; f=((v[p]-m[p,None,None])/(sd[p,None,None]+.1)).reshape(len(p),-1); cc=col[R[p]*M+Q//2,C[p]*M+Q//2]
    return np.concatenate([f,cc-6,(m[p,None]-7),sd[p,None]],1).astype(np.float32)
def make(n):
    rng=np.random.default_rng(abs(hash(n))%2**32); im=Image.open(D+'frames/'+n).convert('RGB'); X,Y=r[n][:2]; fx,fy=-X%1,-Y%1; xs=[];ys=[]
    for _ in range(4):
        ox,oy=rng.random(2)*.999; f=patches(im,ox,oy,110,rng); xs.append(f.astype(np.float16)); ys.append(np.tile([(ox-fx)%1,(oy-fy)%1],(len(f),1)))
    return np.concatenate(xs),np.concatenate(ys)
if __name__=='__main__':
    n=[a for a in good if a.startswith(('07','09','fast_01'))]; 
    with ThreadPoolExecutor(8) as e: z=list(e.map(make,n))
    x=np.concatenate([a for a,_ in z]); y=np.concatenate([b for _,b in z]); np.savez(D+'grid.npz',x=x,y=y); print(len(n),x.shape)
