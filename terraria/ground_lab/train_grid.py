import numpy as np,time,sys,warnings; warnings.filterwarnings('ignore')
from sklearn.neural_network import MLPClassifier
D='E:/Claude Play Games/ground/'; z=np.load(D+'grid.npz'); x=z['x'].astype(np.float32); B=16; out={}; m,s=x.mean(0),x.std(0)+.05; x=(x-m)/s; n=int(len(x)*.93); rng=np.random.default_rng(0)
for a,nm in enumerate('xy'):
    y=(z['y'][:,a]*B).astype(int)%B; c=MLPClassifier((128,64),batch_size=512,learning_rate_init=1e-3,alpha=1e-3,max_iter=1,warm_start=True,random_state=1); c.fit(x[:n],y[:n])
    for e in range(1,9):
        if e in (6,8): c._optimizer.learning_rate=c._optimizer.learning_rate_init=c._optimizer.learning_rate_init/4
        p=rng.permutation(n); c.partial_fit(x[:n][p],y[:n][p])
    q=c.predict(x[n:]); d=np.abs((q-y[n:]+B//2)%B-B//2); print(nm,'single patch exact',(d==0).mean().round(3),'within one bin',(d<=1).mean().round(3),'(luck .19)',flush=True)
    out.update({f'{nm}w{i}':w.astype(np.float32) for i,w in enumerate(c.coefs_)}); out.update({f'{nm}b{i}':w.astype(np.float32) for i,w in enumerate(c.intercepts_)})
np.savez_compressed(D+'gridnet.npz',mean=m,scale=s,**out)
