import math
H=289.7/4
def rail(s):
 a=min(max((s-219)/65,0),math.pi/2)
 return (65*(1-math.cos(a))+max(0,s-219-65*math.pi/2), min(s,219)+65*math.sin(a))
def hinges(s):
 out=[rail(s)]
 for i in range(4):
  p=out[-1]
  def point(t):
   if i==3:
    return (t,289.7-5.7*min(max((t-20)/75,0),1))
   return rail(t)
  lo=p[0] if i==3 else s
  hi=lo+110
  for _ in range(40):
   mid=(lo+hi)/2
   if math.dist(p,point(mid))<H: lo=mid
   else: hi=mid
  out.append(point(hi))
  if i!=3:s=hi
 return out
if __name__=='__main__':
 for s in (0,120,230,240,245,250):print(s,hinges(s))

