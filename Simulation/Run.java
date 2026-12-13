import com.cburch.logisim.file.Loader;
import com.cburch.logisim.proj.Project;
import com.cburch.logisim.comp.ComponentDrawContext;
import com.cburch.logisim.data.Location;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.*;
import javax.imageio.ImageIO;
import java.util.*;
class Run{
public static void main(String[] args)throws Exception{
var file=new Loader(null).openLogisimFile(new File("MACS.circ"));
var project=new Project(file);
for(String name:new String[]{"DotProduct","Matrix3x3"}){
var circuit=file.getCircuit(name);
var state=project.getCircuitState(circuit);var sim=state.getPropagator();sim.propagate();
try(var out=new PrintWriter(name+".csv")){
out.println("PC,X,Y,S,COPY,Y_BIT,TAKE,SUB,RD_BIT,HALT");
for(int i=0;i<1100;i++){
String line="";
for(int[] p:new int[][]{{100,550},{100,650},{100,690},{100,730},{100,770},{300,650},{300,690},{300,730},{300,770},{280,550}}){
var v=state.getValue(Location.create(p[0],p[1],true));line+=v.toHexString()+",";}
if(i<5)System.out.println(line);out.println(line.substring(0,line.length()-1));
if(i==11||i==47||line.endsWith("1,")){
var im=new BufferedImage(2320,1640,BufferedImage.TYPE_INT_RGB);var g=im.createGraphics();g.setColor(Color.WHITE);g.fillRect(0,0,2320,1640);g.scale(2,2);g.setColor(Color.BLACK);g.setRenderingHint(RenderingHints.KEY_ANTIALIASING,RenderingHints.VALUE_ANTIALIAS_ON);
var ctx=new ComponentDrawContext(new javax.swing.JPanel(),circuit,state,g,g);ctx.setShowState(true);ctx.setShowColor(true);circuit.draw(ctx,null);ImageIO.write(im,"png",new File(name+"-"+i+".png"));
}
if(line.endsWith("1,"))break;
for(int j=0;j<2;j++){sim.toggleClocks();sim.propagate();}
}
}
}
System.exit(0);
}}
