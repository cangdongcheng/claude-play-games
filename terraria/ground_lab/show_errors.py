import os, sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from data import *
from PIL import ImageDraw
g=G.Ground(); rows=[]
def check(n):
    im,t,y,li,ok,te,ph,ii,jj=one(n); rr,cc=np.nonzero(ok); p=g.judge(G.features(t,rr,cc)); q=np.full(y.shape,4); q[rr,cc]=p.argmax(1); return n,(q!=y)&ok,q,y,ok,te,ph
def paint(a,size=(800,450)):
    n,bad,q,y,ok,te,(fx,fy)=a; im=Image.open(D+'frames/'+n); im=Image.fromarray(np.clip(np.asarray(im).astype(int)*2+10,0,255).astype(np.uint8)); d=ImageDraw.Draw(im)
    for r0,c0 in zip(*np.nonzero(bad)):
        x0,y0=(c0+fx)*T,(r0+fy)*T; col={1:(255,40,40),0:(255,255,0),2:(255,0,255),3:(0,255,255)}[q[r0,c0]]; d.rectangle((x0+1,y0+1,x0+T-1,y0+T-1),outline=col,width=2)
    return im.resize(size)
if __name__=='__main__':
    with ThreadPoolExecutor(8) as e: z=list(e.map(check,good[::9]))
    acc=[(1-(a[1]&a[5]).sum()/max(1,(a[4]&a[5]).sum()),a) for a in z if (a[4]&a[5]).sum()>150]; acc.sort(key=lambda v:v[0]); print(len(acc),[round(v[0],3) for v in acc][::8])
    w=Image.new('RGB',(1600,1350)); m=len(acc)
    for i,j in enumerate((2,m//12,m//6,m//4,m//3,m//2)): print(acc[j][1][0],round(acc[j][0],3)); w.paste(paint(acc[j][1]),(i%2*800,i//2*450))
    w.save(D+'sheet.png')
