"""Ideal edge model using KiCad net names and physical package pins."""
import subprocess,xml.etree.ElementTree as ET,csv,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
 path=Path(d)/'nets.xml'
 subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(path),'MACS.kicad_sch'],check=True)
 tree=ET.parse(path)
nets={(node.get('ref'),int(node.get('pin'))):net.get('name').split('/')[-1] for net in tree.findall('nets/net') for node in net}
with open('BOM.csv','w') as f:
 w=csv.writer(f);w.writerow(['Reference','Part or signal','Footprint'])
 for c in tree.findall('components/comp'):w.writerow([c.get('ref'),c.findtext('value'),c.findtext('footprint')])
def pin(u,p):return nets['U'+str(u),p]
dp=[3,4,7,8,13,14,17,18]
qp=[2,5,6,9,12,15,16,19]
rp=[11,12,13,14,3,4,5,6]
with open('BitMap.csv','w') as f:
 w=csv.writer(f);w.writerow(['Bit','Load net','194 D','194 Q','86 in','86 out','283 B','283 sum','273 D','273 Q','283 A','165 parallel'])
 for i in range(24):
  j,t=divmod(i,4);b,k=divmod(i,8)
  row=[(1+j,3+t),(1+j,15-t),(9+j,[1,4,9,12][t]),(9+j,[3,6,8,11][t]),(15+j,[6,2,15,11][t]),(15+j,[4,1,13,10][t]),(21+b,dp[k]),(21+b,qp[k]),(15+j,[5,3,14,12][t]),(24+b,rp[k])]
  w.writerow([i,pin(*row[0])]+['U%d.%d'%a for a in row])
v={'GND':0,'3V3':1}
def read(u,p):return v[pin(u,p)]
def word(u,pins):return sum(read(u,p)<<i for i,p in enumerate(pins))
def bank(clk,data=None):
 if data is not None:
  for i in range(8):v['DATA'+str(i)]=(data>>i)&1
 v[clk[0]+'_LOAD']=int(data is not None)
 update={}
 for u in range(1,9):
  if pin(u,11)!=clk:continue
  assert read(u,9) and read(u,1)
  for j in range(4):
   update[pin(u,15-j)]=read(u,j+3 if read(u,10) else 16-j if j else 2)
 # Unused Y outputs retain internal state under their unique NC net names.
 v.update(update)
def clear():
 for u in range(21,24):
  assert pin(u,1)=='ACC_CLR_N' and pin(u,11)=='ACC_CLK'
  for p in qp:v[pin(u,p)]=0
def commit(sub):
 v['SUB']=int(sub)
 for u in range(9,15):
  for a,b,c in [(1,2,3),(4,5,6),(9,10,8),(12,13,11)]:v[pin(u,c)]=read(u,a)^read(u,b)
 for u in range(15,21):
  s=word(u,[5,3,14,12])+word(u,[6,2,15,11])+read(u,7)
  for j,p in enumerate([4,1,13,10,9]):v[pin(u,p)]=(s>>j)&1
 v.update({pin(u,q):read(u,d) for u in range(21,24) for d,q in zip(dp,qp)})
def snapshot():
 reg={u:word(u,rp) for u in range(24,27)}
 n=0
 for i in range(24):
  for u in reg:v[pin(u,9)]=reg[u]>>7
  n=(n<<1)|v['RD_BIT']
  if i<23:reg={u:((reg[u]<<1)&255)|read(u,10) for u in reg}
 return n-(1<<24) if n>>23 else n
def mac(a,b):
 bank('X_CLK',a);bank('Y_CLK',b)
 for i in range(8):
  if v['Y_BIT']:commit(i==7)
  if i<7:bank('X_CLK');bank('Y_CLK')
def dot(a,b):
 clear()
 for x,y in zip(a,b):mac(x,y)
 return snapshot()
clear()
trace=[]
for a,b in [(7,-3),(-2,2),(5,5)]:
 mac(a,b);trace.append(snapshot());assert snapshot()==trace[-1]
assert trace==[-21,-25,0]
print('Cancellation',trace)
A=[[7,-2,5],[-128,1,0],[3,4,-1]]
B=[[-3,1,2],[2,-1,0],[5,3,-4]]
C=[[dot(row,col) for col in zip(*B)] for row in A]
assert C==[[0,24,-6],[386,-129,-256],[-6,-4,10]]
print('Dense matrix',C)
for a in [-128,-3,0,1,7,127]:
 for b in range(-128,128):
  assert dot([a],[b])==a*b
  for sub in (0,1):
   clear();bank('X_CLK',a);commit(0);bank('X_CLK',b);commit(sub)
   assert snapshot()==(a-b if sub else a+b)
for b in [-128,127]:assert dot([-128]*6,[b]*6)==-768*b
print('Passed 1536 multiply, 1536 add, 1536 subtract and both six-term limits')
