"""Makes three_hearts_in_the_dark.html: the cave and obstacle games as one page that works alone. Takes the engine from ../dark_cave_runs.html; run it again after changing that.
Every run is a tape of inputs. The same tape gives the same run, so a run can be checked (check() in the page) and a made-up one is found out."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__)); s = open(os.path.join(HERE, "..", "dark_cave_runs.html"), encoding="utf8").read()
core = s[s.index("const rng="):s.index("let old=0,acc=0;")]
def r(a, b):
    global core
    assert core.count(a) == 1, (a[:70], core.count(a)); core = core.replace(a, b)
r('const ev=(k,a)=>{if(!run||done)return;log.push((tick-last)+k+(a||""));last=tick};', 'const ev=k=>{if(run&&!done)stat[k]=(stat[k]||0)+1};')
r("function make(seed){const R=", "function cave(seed){CW=W;CH=H;const R=")
r("if(far(c,r)<14||r>H-6||", "let up=0;while(at(c,r-1-up)!=\"#\")up++;if(up>14||far(c,r)<14||r>H-6||")          # no lava at the bottom of a deep dark hole: that was unfair (the player's cave 2)
core = core.replace(core[core.index("function load(i){"):core.index("const free=")], "")
r("const cam=()=>[cl(p.x-VW/2,0,W*T-VW),cl(p.y-VH/2-10,0,H*T-VH)];", "const cam=()=>[cl(p.x-VW/2,0,CW*T-VW),cl(p.y-VH/2-10,0,CH*T-VH)];")
core = core.replace(core[core.index("function over(txt){"):core.index("function step(){")], "")
r("function step(){tick++;", "function step(){tick++;feed();")
r(' if(found==3)over("All three hearts in "+(tick/60).toFixed(0)+" s! Send it, or try the next cave.")}', ' if(goal?Math.abs(p.x/T-goal[0])<1.6&&Math.abs(p.y/T-goal[1])<3:found==3)over(true)}')
r("shine(Math.max(0,x0-14)", "if(!lit)shine(Math.max(0,x0-14)")
r(" for(let r=y0;r<=y1;r++)for(let c=x0;c<=x1;c++){const v=1-cl(", " if(goal){q.fillStyle=\"#3B6D11\";q.fillRect(goal[0]*T-a-2,goal[1]*T-b-48,3,48);q.fillRect(goal[0]*T-a,goal[1]*T-b-48,18,12)}\n if(!lit)for(let r=y0;r<=y1;r++)for(let c=x0;c<=x1;c++){const v=1-cl(")
core = core[:core.index("if(!run){q.fillStyle=\"#ffffff\"")] + """if(!run){q.fillStyle="rgba(0,0,0,.6)";q.fillRect(0,12,VW,36);q.fillStyle="#ffffff";q.font="500 16px sans-serif";q.textAlign="center";q.fillText(goal?"Click here, then reach the green flag":"Click here, then find the three hearts",VW/2,36)}
 $("t").textContent=`${(tick/60).toFixed(0)} s${goal?"":`, hearts found ${found} of 3, chests ${chests}`}, health ${p.hp}, torches ${tn}, glowsticks ${gn}, platforms ${pl}, rope ${rp}, deaths ${dead}${tape?", replay":""}`}
"""
open(os.path.join(HERE, "three_hearts_in_the_dark.html"), "w", encoding="utf8").write(open(os.path.join(HERE, "page.html"), encoding="utf8").read().replace("/*CORE*/", core))
print("three_hearts_in_the_dark.html", os.path.getsize(os.path.join(HERE, "three_hearts_in_the_dark.html")), "bytes")
