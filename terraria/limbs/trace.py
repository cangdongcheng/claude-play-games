"""trace.py SEED ROWS [calm] [true] [log] [fail SKILL N [want=2,5,1)]]    one practice cave, seen from outside: what I believe (left) beside what is true (right)
log: every step; fail: stop at the Nth time this skill fails and show the last second of it. Never draw "true" caves: they come from my own world."""
import sys; from exam import *; from look import show
import skills as S
seed=int(sys.argv[1]); foes=0 if "calm" in sys.argv else 2.0
want_=next((q[5:] for q in sys.argv if q.startswith("want=")),"")
if "fail" in sys.argv:
    name=sys.argv[sys.argv.index("fail")+1]; left=[int(sys.argv[sys.argv.index("fail")+2])]; old=getattr(S,name)
    def spy(b,*a):
        k0=(w.x/16,w.y/16); lines=[]; g=old(b,*a); i=next(g)
        if left[0]>0: cap=[]
        import copy; kk=b.atlas.kind.copy() if 0 else None; c,r=int(b.s.x)+2600,int(b.s.y)+1300; before=b.atlas.kind[c-14:c+15,r-10:r+7].copy()
        while True:
            lines.append(f"{w.tick/60:6.2f} true {w.x/16:6.2f} {w.y/16:6.2f} v {w.vx*3.75:5.1f} {w.vy*3.75:5.1f} seen {b.s.x:6.2f} {b.s.y:6.2f} {'calm' if b.s.ground else '    '} {'ROPE' if w.rope else ''} side {i.side} up {i.up} climb {i.climb} slot {i.slot} {w.slot} use {i.use} ropes {w.ropes}")
            s=yield i
            try: i=g.send(s)
            except StopIteration as e: end=e.value; break
        if end!="done" and (not want_ or str(a).replace(" ","").endswith(want_)):
            left[0]-=1
            if left[0]==0:
                print(name,a,end,"from",k0); print("\n".join(lines[-45:])); show(b,w,11,9); sys.exit()
        return end
    setattr(S,name,spy)
w,put=world(seed,"true" if "true" in sys.argv else "made",foes); bk=Book(); b=Body(Practice(w),bk,say=lambda *q: print(round(w.tick/60),*q))
try: print(b.run(skills.hearts(b,600,2),630))
except Exception as e: import traceback; traceback.print_exc()
for r in bk.rows[-int(sys.argv[2]):]: print(r)
print("got",w.got,"t",w.tick//60,"hurt",w.hurt[-5:]); show(b,w,34,18)

if "log" in sys.argv:
    last=None
    for r in bk.rows: print(f"{r['t']:6.1f} {r['skill']:8} {r['end'][:34]:34} {r['s']:5} lost {r['lost']:3} at {r['at']}")
