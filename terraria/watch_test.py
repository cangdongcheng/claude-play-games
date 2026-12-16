import sys; sys.argv=["turret.py","0"]; import turret as u, time
n=0
for k in range(90):
    q=u.target()
    if q and k>12: n+=1; print(k,[round(float(v)) for v in q])
print("would have shot",n,"of 78 looks")
