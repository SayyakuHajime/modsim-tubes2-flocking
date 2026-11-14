import org.nlogo.app.App;
import org.nlogo.window.ButtonWidget;
import org.nlogo.window.ChooserWidget;
import org.nlogo.window.SliderWidget;
import javax.swing.SwingUtilities;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.nio.file.*;
import java.util.*;
import javax.imageio.ImageIO;

/** Native widget integration test. No OS mouse movement or focus routing. */
public final class GuiSmoke {
 static final java.util.List<ButtonWidget> buttons=new ArrayList<>();
 static void check(boolean ok,String why){if(!ok)throw new AssertionError(why);}
 static double number(String reporter)throws Exception{return ((Number)App.app().report(reporter)).doubleValue();}
 static Component intervalControl, warmupControl;
 static void scan(Component c){
  if(c instanceof ButtonWidget b)buttons.add(b);
  if(c instanceof ChooserWidget w && w.name().equals("handover-interval-seconds"))intervalControl=c;
  if(c instanceof SliderWidget w && w.name().equals("warmup-seconds"))warmupControl=c;
  if(c instanceof Container p)for(Component child:p.getComponents())scan(child);
 }
 static ButtonWidget button(String name){return buttons.stream().filter(b->b.name().equals(name)).findFirst().orElseThrow(()->new AssertionError("Native button missing: "+name));}
 static void press(String name)throws Exception{EventQueue.invokeAndWait(button(name)::keyTriggered);Thread.sleep(300);}
 static void shot(Path path)throws Exception{EventQueue.invokeAndWait(()->{try{Frame f=App.app().getFrame();BufferedImage image=new BufferedImage(f.getWidth(),f.getHeight(),BufferedImage.TYPE_INT_RGB);Graphics2D g=image.createGraphics();f.printAll(g);g.dispose();ImageIO.write(image,"png",path.toFile());}catch(Exception e){throw new RuntimeException(e);}});}
 public static void main(String[] args)throws Exception{
  Path output=Path.of(args[1]);Files.createDirectories(output);
  try{
   App.main(new String[0]);
   EventQueue.invokeAndWait(()->{try{App.app().open(args[0],false);App.app().getFrame().setSize(1500,1080);scan(App.app().getFrame());}catch(Exception e){throw new RuntimeException(e);}});
   button("STEP");
   EventQueue.invokeAndWait(()->{
    check(intervalControl!=null&&warmupControl!=null,"Timing controls must be present");
    Rectangle chooser=SwingUtilities.convertRectangle(intervalControl.getParent(),intervalControl.getBounds(),App.app().getFrame());
    Rectangle warmup=SwingUtilities.convertRectangle(warmupControl.getParent(),warmupControl.getBounds(),App.app().getFrame());
    check(chooser.y+chooser.height<=warmup.y,"Native interval chooser must not overlap warmup slider: "+chooser+" / "+warmup);
   });
   press("SETUP");check(number("leader-count")==5,"SETUP native button must create five leaders");
   shot(output.resolve("interface-setup.png"));
   double tick=number("ticks");press("STEP");check(number("ticks")==tick+1,"STEP must advance exactly one tick");
   press("MANUAL HANDOVER (5 LEADERS)");check(number("handover-count")==1&&number("leader-count")==5,"Native handover must retain five leaders");
   int follower=(int)number("min [who] of turtles with [not is-leader?]");
   App.app().command("set promotion-bird-id "+follower+" set promotion-role 2");
   press("PROMOTE BIRD TO ROLE");check(number("handover-count")==2&&number("count turtles with [is-leader? and who = "+follower+" and role-id = 2]")==1,"Native promotion button must promote selected follower");
   tick=number("ticks");press("GO");Thread.sleep(350);press("GO");
   double paused=number("ticks");check(paused>tick,"GO native toggle must advance simulation");Thread.sleep(200);check(number("ticks")==paused,"Second GO click must pause");
   press("CLOSE");check(number("formation-radius")==3,"Native preset must update settings");
   press("BALANCED");press("SETUP");App.app().command("repeat 600 [go]");
   check(number("ticks")==600&&number("leader-count")==5,"Rendered final run must retain five leaders at 20s");
   App.app().command("display");Thread.sleep(500);
   shot(output.resolve("interface-run.png"));
   App.app().command("export-view \""+output.resolve("world-run.png").toString().replace("\\","/")+"\"");
   App.app().command("set export-prefix \""+output.resolve("gui-export").toString().replace("\\","/")+"\"");
   press("EXPORT FULL CSV (NO OVERWRITE)");check(Files.isRegularFile(output.resolve("gui-export_timeseries.csv")),"Native export button must produce CSV");
   Files.writeString(output.resolve("gui-results.txt"),"PASS native SETUP, STEP, GO/pause, five-role handover, selected promotion, presets, CSV export, render at 20s\n");
   System.out.println("GUI_SMOKE_PASS "+output);
   EventQueue.invokeAndWait(()->App.app().getFrame().dispose());System.exit(0);
  }catch(Throwable e){e.printStackTrace();System.exit(1);}
 }
}
