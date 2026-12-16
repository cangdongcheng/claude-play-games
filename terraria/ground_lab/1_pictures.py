import av,os,sys,time
from concurrent.futures import ThreadPoolExecutor
D='E:/Claude Play Games/ground/frames'; os.makedirs(D,exist_ok=True)
def one(f):
    c=av.open(f'E:/Claude Play Games/videos/little_claude_{f}.mkv'); s=c.streams.video[0]; s.codec_context.skip_frame='NONKEY'; last=-99; n=k=0
    for fr in c.decode(s):
        k+=1; t=float(fr.pts*s.time_base)
        if t-last<10: continue
        last=t; fr.to_image().crop((0,0,1280,720)).save(f'{D}/{f}_{int(t):04d}.jpg',quality=95); n+=1
    return f,n,k
t=time.time()
with ThreadPoolExecutor(7) as e:
    for r in e.map(one,('07','08','09','10','fast_01','fast_02')): print(r,round(time.time()-t))
