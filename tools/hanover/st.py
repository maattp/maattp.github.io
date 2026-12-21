import sys,math
# street views: s v side(N/S) [pitch] [tod] -> shot args
o=[]
for a in sys.argv[1:]:
    p=a.split(','); f=p[0]; s,v=float(p[1]),float(p[2]); yaw=float(p[3]); pit=p[4] if len(p)>4 else '5'; tod=p[5] if len(p)>5 else '14'
    x0,z0,x1,z1=dict(E=(950,-234,2550,-585),A=(-150,6,300,-92.6),W=(-330,17.4,-190,14.2))[f]; L=math.hypot(x1-x0,z1-z0); ux,uz=(x1-x0)/L,(z1-z0)/L
    o.append(f"{x0+ux*s-uz*v:.1f},{z0+uz*s+ux*v:.1f},1.7,{yaw+math.degrees(math.atan2(-uz,ux)):.1f},{pit},{tod}")
print('\n'.join(o))
