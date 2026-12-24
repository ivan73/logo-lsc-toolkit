import java.io.*;
// Prüft den Rahmen mit dem echten Java-Leser: java java/Pruefe.java datei.lsc
public class Pruefe{public static void main(String[] a)throws Exception{for(String f:a){ObjectInputStream in=new ObjectInputStream(new FileInputStream(f));
int v=in.readInt();in.readInt();int z=in.readInt();int n=in.readInt();int ok=0;String e="";
for(int i=0;i<=n;i++){try{in.readObject();ok++;}catch(ClassNotFoundException x){ok++;}catch(Exception x){e=x.toString();break;}}
System.out.println(f+" v"+v+" zoom"+z+" n="+n+" gelesen="+ok+" rest="+in.read()+" "+e);}}}
