import numpy as np, json, os, time
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
D='E:/Claude Play Games/ground/'; w=np.load(D+'world.npz'); k,wa=w['kind'],w['wall']; T=32/3
q=json.load(open(D+'places.json'))
SOLID=np.zeros(800,bool)
SOLID[[0,1,2,6,7,8,9,30,38,40,53,57,59,60,161,147,396,397,398,203,199,25,23,56,58,22,37,39,41,43,44,45,46,47,48,51,52,54,62,63,64,65,66,67,68,70,75,76,109,112,116,117,118,119,120,121,122,123,124,140,145,146,148,150,151,152,153,154,155,156,157,158,159,160,162,163,164,166,167,168,169,175,176,177,188,189,190,191,192,193,194,195,196,197,200,202,206,208,211,221,222,223,224,225,226,229,230,232,234,248,249,250,251,252,253,255,256,257,258,259,260,261,262,263,264,265,266,267,268,272,273,274,311,312,313,321,322,325,326,327,328,329,346,347,348,350,357,367,368,369,370,371,383,384,385,399,400,401,402,403,404,407,408,409,415,416,417,418,426,472,473,474,477,478,479,492,495,496,498,500,501,502,503]]=True
SOLID[[51,52,62,160*0+205]]=False
def edges(f):
    g=np.asarray(Image.open(f)).astype(np.float32).sum(2); g=np.log(g+20); x=np.zeros_like(g); y=np.zeros_like(g)
    x[:,1:]=np.abs(np.diff(g,axis=1)); y[1:]=np.abs(np.diff(g,axis=0)); e=[np.minimum(v,.6) for v in (x,y)]
    for v in e: v[:60,:340]=0; v[:20]=0; v[:20+210,1070:]=0; v[:,:3]=v[:,-3:]=v[-3:]=0; v[330:390,610:670]=0
    return e
def fit(name):
    px,py,_,_=q[name]; i0,j0=int(px)-66,int(py)-40; s=(SOLID[np.maximum(k[i0:i0+132,j0:j0+80],0)]&(k[i0:i0+132,j0:j0+80]>=0)).T
    H,W=800,1408; ix=(np.arange(W)/T).astype(int).clip(0,131); iy=(np.arange(H)/T).astype(int).clip(0,79); m=s[np.ix_(iy,ix)].astype(np.float32)
    mx=np.zeros_like(m); my=np.zeros_like(m); mx[:,1:]=np.abs(np.diff(m,axis=1)); my[1:]=np.abs(np.diff(m,axis=0))
    ex,ey=edges(D+'frames/'+name); c=0
    for a,b in ((ex,mx),(ey,my)):
        if b.sum()<5: continue
        c=c+np.fft.irfft2(np.conj(np.fft.rfft2(a-a.mean(),(H,W)))*np.fft.rfft2(b),(H,W))
    if np.isscalar(c): return None
    # expected corner of the picture in the mask
    u=(px-i0)*T-640; v=(py-j0)*T-360; R=40; ys=np.arange(int(v)-R,int(v)+R+1); xs=np.arange(int(u)-R,int(u)+R+1)
    z=c[np.ix_(ys%H,xs%W)]; a,b=np.unravel_index(int(z.argmax()),z.shape); peak=z[a,b]; t=z.copy(); t[max(0,a-4):a+5,max(0,b-4):b+5]=-9e9
    return float(i0+xs[b]/T),float(j0+ys[a]/T),float(peak/(t.max()+1e-6)),float(xs[b]-u),float(ys[a]-v)
if __name__=='__main__':
    n=[x for x in q if q[x][2]<.85*q[x][3]]; t=time.time()
    with ThreadPoolExecutor(8) as e: r=list(e.map(fit,n))
    r={a:b for a,b in zip(n,r) if b}; json.dump(r,open(D+'fine.json','w')); z=np.array(list(r.values())); print(len(r),round(time.time()-t),'s')
    print('peak ratio',np.percentile(z[:,2],[5,25,50,75,95]).round(2)); good=z[z[:,2]>1.25]; print(len(good),'shift x',np.percentile(good[:,3],[5,25,50,75,95]).round(1),'y',np.percentile(good[:,4],[5,25,50,75,95]).round(1))
