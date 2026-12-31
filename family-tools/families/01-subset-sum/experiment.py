import random,math,statistics,json,csv,hashlib,sys
from family_tool import *
rng=random.Random(20261230)
# calibration
cal=sum(1 for _ in range(300) if (lambda w,t: exact_count(w,t)==brute(w,t))(
    [rng.randint(1,50) for _ in range(12)],rng.randint(0,300)))
print("calibration exact=brute",cal,"/300")
rows=[]
def fam(name,n,W,r):
    if name=="uniform": return [r.randint(1,W) for _ in range(n)]
    if name=="equal": return [W//2]*n
    if name=="clustered": return [r.choice([W//10,W//10+1,9*W//10]) for _ in range(n)]
    if name=="geometric": return [max(1,int(1.5**i)) for i in range(n)]
    if name=="sparse": return [r.choice([1,2,3,1000,2000]) for _ in range(n)]
    if name=="two-scale": return [r.randint(1,10) if i%2 else r.randint(500,1000) for i in range(n)]
# counts per family centre + small
for name in ["uniform","equal","clustered","geometric","sparse","two-scale"]:
    for n in [16,20,24,28]:
        for k in range(20):
            r=random.Random(hash((name,n,k))&0xffffffff)
            w=fam(name,n,200,r); t=round(sum(w)/2)
            S=exact_count(w,t); P=predicted(w,t); C=ceiling(w,t,intervals=4000)
            rows.append(dict(cell=f"count-{name}",n=n,S=S,pred=P,ratio=(S/P if P>0 else None),
                             ceiling=C,breaks=int(S>C)))
# existence + unplanted distribution near door: W=c 2^n/sqrt(n)
exist=[]
for n in [20,24,28]:
    for c in [0.1,0.3,1.0]:
        W=max(10,int(c*2**n/math.sqrt(n)))
        for k in range(60):
            r=random.Random(900000+n*1000+int(c*10)*100+k)
            w=[r.randint(1,W) for _ in range(n)]; t=round(sum(w)/2)
            S=exact_count(w,t); lam=max(predicted(w,t),0)
            exist.append((n,c,S,lam))
            rows.append(dict(cell="existence-door",n=n,S=S,pred=lam,ratio=None,ceiling=None,breaks=0))
# effort larger unplanted
eff=[]
for n,W in [(28,1000),(32,10000)]:
    for k in range(15):
        r=random.Random(700000+n*100+k); w=[r.randint(1,W) for _ in range(n)]; t=round(sum(w)/2)
        e=effort_exact(w,t); p=effort_predicted(w,t); eff.append(e/p if p else None)
# asymptotics: lambda scaling at centre, W fixed, n grows (formula + exact to 36)
asym=[]
for n in [16,20,24,28,32,36,48,64,96,128]:
    r=random.Random(5000+n); w=[r.randint(1,200) for _ in range(n)]; t=round(sum(w)/2)
    asym.append(dict(n=n,pred=predicted(w,t),exact=(exact_count(w,t) if n<=36 else None)))
summary={}
for name in ["uniform","equal","clustered","geometric","sparse","two-scale"]:
    for n in [16,20,24,28]:
        rs=[x["ratio"] for x in rows if x["cell"]==f"count-{name}" and x["n"]==n and x["ratio"]]
        if rs: summary[f"{name}-n{n}"]=round(statistics.median(rs),4)
obs=sum(1 for _,_,S,_ in exist if S>0)/len(exist)
exp=sum(1-math.exp(-lam) for _,_,_,lam in exist)/len(exist)
# KS unplanted vs Poisson(lam) pooled via CDF at S
def pois_cdf(k,lam):
    return sum(math.exp(-lam)*lam**i/math.factorial(i) for i in range(k+1)) if lam<700 else 1.0
ks=max(abs(sum(1 for _,_,S,_ in exist if S<=k)/len(exist)-
           sum(pois_cdf(k,lam) for _,_,_,lam in exist)/len(exist)) for k in range(0,40))
out=dict(calibration=f"{cal}/300",count_median_ratios=summary,
  ceiling_breaks=sum(x["breaks"] for x in rows),ceiling_rows=sum(1 for x in rows if x["ceiling"]),
  existence_observed=round(obs,4),existence_predicted=round(exp,4),
  unplanted_ks=round(ks,4),effort_median_ratio=round(statistics.median(eff),4),
  asymptotics=asym)
print(json.dumps(out,indent=1))
json.dump(out,open("results-summary.json","w"),indent=1)
with open("results.csv","w",newline="") as f:
    wr=csv.DictWriter(f,fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
