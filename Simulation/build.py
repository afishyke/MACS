from xml.etree.ElementTree import Element,SubElement,tostring,indent
from pathlib import Path
out=Path('header.xml').read_text()
def comp(lib,name,x,y,**kw):
 t=SubElement(c,'comp',lib=str(lib),name=name,loc=f'({x},{y})')
 for k,v in kw.items():
  if k=='contents':SubElement(t,'a',name=k).text=v
  else:SubElement(t,'a',name=k,val=str(v))
def wire(x,y,X,Y):
 if (x,y)!=(X,Y):SubElement(c,'wire',{'from':f'({x},{y})','to':f'({X},{Y})'})
def text(x,y,s,size=16):comp(8,'Text',x,y,text=s,font=f'SansSerif bold {size}')
def tun(x,y,n,w=1,f='east'):comp(0,'Tunnel',x,y,label=n,width=w,facing=f,labelfont='SansSerif bold 12')
def inp(x,y,n,w=1,l=20):
 if type(n)==int:comp(0,'Constant',x-l,y,width=w,value=hex(n))
 else:tun(x-l,y,n,w)
 wire(x-l,y,x,y)
def dest(x,y,n,w=1,l=20):wire(x,y,x+l,y);tun(x+l,y,n,w,'west')
def down(x,y,n,d=30):
 wire(x,y,x,y+d);tun(x,y+d,n,1,'north')
def reg(x,y,w,en,clear='RESET'):
 comp(4,'Register',x,y,width=w,appearance='classic')
 inp(x-30,y+10,en);down(x-20,y+20,'CLK',40);wire(x-10,y+20,x-10,y+40);dest(x-10,y+40,clear)
def pin(x,y,n,w=1):
 inp(x,y,n,w);comp(0,'Pin',x,y,type='output',width=w,facing='west',label=n,labelloc='east',radix='16' if w>1 else '2',appearance='classic')
def gate(x,y,k,a,b,n):
 comp(1,k+' Gate',x,y,size=30,inputs=2);inp(x-30,y-10,a);inp(x-30,y+10,b);dest(x,y,n)
def split(x,y,n,groups):
 comp(0,'Splitter',x,y,fanout=len(groups),incoming=n,spacing=2,**{'bit'+str(i):g for i,g in enumerate(sum(([j]*z for j,z in enumerate(groups)),[]))})
def ext(x,y,w):comp(0,'Bit Extender',x,y,in_width=w,out_width=24,type='sign')
def bank(y,n,w,load,en,shift,src):
 comp(3,'Shifter',580,y-10,width=w,shift=shift);inp(540,y-20,n,w);inp(540,y,1,5 if w==24 else 3)
 comp(2,'Multiplexer',750,y,width=w,enable='false');wire(580,y-10,720,y-10)
 if n=='X':ext(650,y+10,8);inp(610,y+10,src,8);wire(650,y+10,720,y+10)
 else:inp(720,y+10,src,w)
 down(730,y+20,load);reg(910,y,w,en);wire(750,y,880,y);dest(910,y,n,w)
 if n!='X':
  split(1000,y+20,w,[1,7] if w==8 else [23,1]);inp(1000,y+20,n,w)
  dest(1020,y-10 if w==8 else y+10,'Y_BIT' if w==8 else 'RD_BIT')
names=['DATA','XL','YL','SHIFT','MAC','SUB','CLR','SNAP','READ','HALT']
A=[[7,-2,5],[-128,1,0],[3,4,-1]];B=[[-3,1,2],[2,-1,0],[5,3,-4]]
for title in ['DotProduct','Matrix3x3','Workbench']:
 c=Element('circuit',name=title)
 SubElement(c,'a',name='simulationFrequency',val='8.0')
 text(240,30,'MACS    /    '+title,23)
 comp(0,'Clock',80,80,label='Tick',labelloc='west');dest(80,80,'CLK')
 comp(0,'Pin',260,80,label='Reset',labelloc='west');dest(260,80,'RESET')
 if title!='Workbench':
  program=[]
  def op(*flags,data=0):program.append((data&255)+sum(1<<(7+names.index(k)) for k in flags))
  for row in A[:1 if title=='DotProduct' else 3]:
   for col in list(zip(*B))[:1 if title=='DotProduct' else 3]:
    op('CLR')
    for j,(a,b) in enumerate(zip(row,col)):
     op('XL',data=a);op('YL',data=b)
     for i in range(7):op('MAC','SHIFT')
     op('MAC','SUB')
     if title=='DotProduct' or j==2:
      op('SNAP')
      for _ in range(24):op('READ')
  op('HALT')
  comp(3,'Adder',130,160,width=10);inp(90,150,'PC',10);inp(90,170,1,10);inp(110,140,0,1,10)
  reg(300,160,10,'RUN');wire(130,160,270,160);dest(300,160,'PC',10)
  comp(1,'NOT Gate',130,220,size=30);inp(100,220,'HALT');dest(130,220,'RUN')
  comp(4,'ROM',90,360,addrWidth=10,dataWidth=17,appearance='classic',contents='addr/data: 10 17\n'+' '.join('%x'%z for z in program)+'\n')
  inp(90,370,'PC',10);wire(330,420,350,420);split(350,420,17,[8]+[1]*9)
  for i,n in enumerate(names):dest(370,230+i*20,n,8 if not i else 1,10)
  text(190,310,'01    /    Control sequence')
  pin(100,550,'PC',10);pin(280,550,'HALT')
 else:
  for i,n in enumerate(names[:-1]):
   x=100+180*(i%2);y=150+60*(i//2);w=8 if not i else 1
   comp(0,'Pin',x,y,label=n,width=w,radix='16' if w==8 else '2');dest(x,y,n,w)
  text(210,480,'Set controls before each rising edge')
 text(740,30,'02    /    Operand registers',19)
 bank(100,'X',24,'XL','XE','ll','DATA');bank(240,'Y',8,'YL','YE','lr','DATA')
 gate(550,350,'OR','XL','SHIFT','XE');gate(750,350,'OR','YL','SHIFT','YE');gate(960,350,'AND','Y_BIT','MAC','TAKE')
 text(750,400,'03    /    Signed add and commit',19)
 ext(540,480,1);inp(500,480,'SUB')
 comp(1,'XOR Gate',650,470,width=24,size=30,inputs=2);wire(540,480,610,480);inp(610,460,'X',24)
 comp(3,'Adder',780,460,width=24);wire(650,470,740,470);inp(740,450,'S',24);inp(760,440,'SUB');dest(760,480,'CARRY')
 reg(940,460,24,'TAKE','CLEAR');wire(780,460,910,460);dest(940,460,'S',24)
 gate(550,540,'OR','CLR','RESET','CLEAR')
 text(780,590,'04    /    Snapshot and serial shift',19)
 bank(660,'COPY',24,'SNAP','RE','ll','S');gate(550,740,'OR','SNAP','READ','RE')
 text(210,610,'05    /    Live state',19)
 for i,(n,w) in enumerate([('X',24),('Y',8),('S',24),('COPY',24),('Y_BIT',1),('TAKE',1),('SUB',1),('RD_BIT',1)]):
  pin(100+i//4*200,650+(i%4)*40,n,w)
 indent(c);out+=tostring(c,encoding='unicode')+'\n'
Path('MACS.circ').write_text(out+'</project>\n')
