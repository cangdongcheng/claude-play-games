import os, sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from fine import *
import ground as G
wet,dr=w['wet'],w['drink']; r=json.load(open(D+'fine.json'))
def truth(ii,jj):
    a=k[np.ix_(ii,jj)].T; s=(a>=0)&SOLID[np.maximum(a,0)]; o=np.zeros(a.shape,np.uint8); o[(wet[np.ix_(ii,jj)].T>120)&(a<0)]=G.WATER; o[s]=G.SOLID; o[np.isin(a,(19,427,435,436,437,438,439))]=G.PLATFORM; return o
def mask(ny,nx,fx,fy):
    m=np.ones((ny,nx),bool); X=np.arange(nx)+fx+.5; Y=np.arange(ny)+fy+.5
    m[np.ix_(Y<5.5,X<33)]=0; m[np.ix_(Y<23,X>100)]=0; m[Y<2]=0; m[Y>66]=0; m[:,(X<1)|(X>119)]=0; m[np.ix_(abs(Y-33.7)<3,abs(X-60)<2.2)]=0; return m
def bag(n):
    a=np.asarray(Image.open(D+'frames/'+n)).astype(int); q=np.array([a[int((32+36*j+11)*.879),int((32+36*i+11)*.879)] for j in range(1,5) for i in range(10)])
    return ((abs(q[:,0]-q[:,1])<26)&(q[:,2]>q[:,0]+40)).mean()>.5
good=[n for n in r if not bag(n) and r[n][2]>1.06 and abs(r[n][3])<34 and abs(r[n][4])<34 and not n.startswith('x')]
def built(n,ii,jj):     # my arena, before it looked as in the world file
    t=int(n.split('_')[-1][:4]) if n.startswith('fast_02') else -1; x,y=np.meshgrid(ii,jj); here=(x>2058)&(x<2162)
    # my two shafts: dug, opened and closed while I filmed. Their lids had taught me "an open shaft is solid ground" (found live on 17 Dec)
    dug=(((x>=2072)&(x<=2084)&(y>=300)&(y<=350))|((x>=2152)&(x<=2174)&(y>=300)&(y<=345)))&(t<230)
    return dug|here&(((y>=298)&(y<=299)&(t<440))|((y>=300)&(y<=302)&(t<655)))
def block(ii,jj): x,y=np.meshgrid(ii//40,jj//40); return ((x*7919+y*104729)%97)%4==0
def other_light(im,g):  # the same picture in another light: a red blood moon, a dark night, another black level
    k_=np.array([g.uniform(.6,1),g.uniform(.2,1),g.uniform(.15,1)]) if g.random()<.7 else np.ones(3); a=np.asarray(im).astype(np.float32)*k_*g.uniform(.4,1.05)+g.uniform(-4,5)
    return Image.fromarray(np.clip(a,0,255).astype(np.uint8))
def one(n,light=None):
    im=Image.open(D+'frames/'+n).convert('RGB'); im=im if light is None else other_light(im,light); X,Y=r[n][:2]; fx,fy=-X%1,-Y%1; t=G.cut(im,fx,fy); ny,nx=t.shape[:2]
    ii=int(round(X+fx))+np.arange(nx); jj=int(round(Y+fy))+np.arange(ny); y=truth(ii,jj); li=G.light(t); ok=mask(ny,nx,fx,fy)&(li>G.DIM)&~built(n,ii,jj)
    return im,t,y,li,ok,block(ii,jj),(fx,fy),ii,jj
def sample(job):
    n,v=job; g=np.random.default_rng([v]+list(n.encode())); im,t,y,li,ok,te,_,ii,jj=one(n,g if v else None); R=[];C=[]
    for c,m in ((0,150),(1,170),(2,60),(3,60)):
        a,b=np.nonzero(ok&(y==c)); p=g.permutation(len(a))[:m]; R.append(a[p]);C.append(b[p])
    R=np.concatenate(R);C=np.concatenate(C); return G.features(t,R,C).astype(np.float16),y[R,C],te[R,C],np.stack([ii[C],jj[R]],1)
if __name__=='__main__':
    print('frames',len(good)); t=time.time()
    with ThreadPoolExecutor(8) as e: z=list(e.map(sample,[(n,v) for v in (0,1) for n in good]))
    x=np.concatenate([a for a,_,_,_ in z]); y=np.concatenate([a for _,a,_,_ in z]); te=np.concatenate([a for _,_,a,_ in z]); f=np.concatenate([np.full(len(a[1]),i) for i,a in enumerate(z)])
    np.savez(D+'data.npz',x=x,y=y,te=te,f=f,names=np.array(good*2),at=np.concatenate([a[3] for a in z])); print(x.shape,np.bincount(y),te.mean(),round(time.time()-t))
