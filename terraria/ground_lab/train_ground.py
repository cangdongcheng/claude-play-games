import numpy as np,time,sys,warnings; warnings.filterwarnings('ignore')
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import confusion_matrix
D='E:/Claude Play Games/ground/'; z=np.load(D+'data.npz'); x=z['x'].astype(np.float32); y=z['y'].astype(int); te=z['te']; f=z['f']; nm=z['names']; at=z['at']
m=x[~te].mean(0); s=x[~te].std(0)+.05; x=(x-m)/s; rng=np.random.default_rng(0)
def fit(a,b,ep,size=(192,96),show=False):
    c=MLPClassifier(size,batch_size=512,learning_rate_init=8e-4,alpha=1e-3,max_iter=1,warm_start=True,random_state=1); c.fit(a,b)
    for e in range(1,ep):
        if e in (ep-4,ep-2): c._optimizer.learning_rate=c._optimizer.learning_rate_init=c._optimizer.learning_rate_init/4
        p=rng.permutation(len(b)); c.partial_fit(a[p],b[p])
    return c
tr=np.nonzero(~te)[0]; t=time.time(); blk=(at[:,0]//40*31+at[:,1]//40*17)%2; keep=np.ones(len(y),bool)          # two halves judge each other's labels
for h in (0,1):
    c=fit(x[tr[blk[tr]==h]],y[tr[blk[tr]==h]],5); o=tr[blk[tr]!=h]; p=c.predict_proba(x[o])[np.arange(len(o)),y[o]]; keep[o]=p>.04
print('doubtful training labels left out',(~keep).sum(),round(time.time()-t),'s')
def report(c,w,name):
    pr=c.predict(x[w]); cm=confusion_matrix(y[w],pr,labels=[0,1,2,3]); print(f'{name}: {(pr==y[w]).mean():.4f} of {w.sum()}; found',(cm.diagonal()/np.maximum(1,cm.sum(1))).round(3),'right when said',(cm.diagonal()/np.maximum(1,cm.sum(0))).round(3),flush=True); return pr
a=tr[keep[tr]]; c=fit(x[a],y[a],12); late=np.char.startswith(nm[f],'fast'); print(round(time.time()-t),'s')
report(c,te,'unseen places, all films'); report(c,te&late,'unseen places, late films (file is true)'); report(c,te&(at[:,1]>345),'unseen places, underground'); pr=report(c,te&~late&(at[:,1]<=345),'unseen, surface, old films')
np.savez_compressed(sys.argv[1],mean=m,scale=s,**{f'w{i}':w.astype(np.float32) for i,w in enumerate(c.coefs_)},**{f'b{i}':w.astype(np.float32) for i,w in enumerate(c.intercepts_)})
