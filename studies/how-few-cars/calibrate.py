"""Fit the damping and the rival power law on three periods in England. Prints a table for each value tried."""
import numpy as np

import jam
import life

per=("2020-10","2021-03","2022-03")
rows=[]
def vk(c,w,s,km):
    ok=life.whole(c);f=np.where(ok[:,:,None],c['flow'],np.nan)[s][:,:,w];return float((np.nansum(np.nanmean(f,1),1)*km[s]).sum())
for city,name,b,l in life.each(per):
    km,free,s=jam.lengths(b['sites']),jam.free_speed(b['speed']),life.pair(b,l)
    if len(s)<10: continue
    R=(slice(24,40),slice(60,76))
    ch=sum(vk(l,w,s,km) for w in R)/sum(vk(b,w,s,km) for w in R)-1
    a,bb=life.delay(b,s,km,free),life.delay(l,s,km,free)
    rows.append((city,name,ch,a,bb,life.curve(b,s,km,free)))
A=np.array([r[3] for r in rows]);B=np.array([r[4] for r in rows]);x=np.array([r[2] for r in rows]);n=np.array([r[1] for r in rows])
for f in (.1,.15,.2,.25,.3,.35,.4,.5,.7,1):
    p=np.array([np.interp(-r[2]*f,jam.CUTS,r[5]) for r in rows])
    print('f',f,'abs hours err',round(abs(p*A-B).sum()/A.sum(),3),'median',round(np.median(abs(p-B/A)),3),'pooled',[ (round((p*A)[n==k].sum()/A[n==k].sum(),2),round(B[n==k].sum()/A[n==k].sum(),2)) for k in per])
for b in (3,4,5,6,7,8,9,10,11,12,14):
    p=(1+x)**b
    print('b',b,'half at',round(1-.5**(1/b),3),round(abs(p*A-B).sum()/A.sum(),3),'median',round(np.median(abs(p-B/A)),3),'pooled',[ round((p*A)[n==k].sum()/A[n==k].sum(),2) for k in per])
print([(r[0],r[1],round(r[2],3),round(r[4]/r[3],2)) for r in rows])
