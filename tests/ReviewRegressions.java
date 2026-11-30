import org.nlogo.headless.HeadlessWorkspace;

/** Independent review regressions against production model behavior. */
public class ReviewRegressions {
 static void check(boolean condition,String message){if(!condition)throw new AssertionError(message);}
 static double n(HeadlessWorkspace w,String expression)throws Exception{return ((Number)w.report(expression)).doubleValue();}
 public static void main(String[] args)throws Exception{
  HeadlessWorkspace w=HeadlessWorkspace.newInstance();
  try{
   w.open(args[0]);
   w.command("set population 30 set auto-handover? false setup");
   String test=args[1];
   if(test.equals("separation-repels")){
    w.command("set separation-weight 1 set alignment-weight 0 set cohesion-weight 0 set leader-weight 0 set noise-amplitude 0 set perception-radius 1.5 ask turtles [setxy 30 20 set vel-x 0 set vel-y 0] ask turtle 5 [setxy 0 0] ask turtle 6 [setxy 1 0] update-flock");
    check(n(w,"[vel-x] of turtle 5")<0,"Separation must push the left bird LEFT, away from its right neighbor");
    check(n(w,"[vel-x] of turtle 6")>0,"Separation must push the right bird RIGHT, away from its left neighbor");
    check(n(w,"[distance turtle 6] of turtle 5")>1,"Pure separation must increase inter-bird distance");
   }else if(test.equals("recovery-includes-disruption")){
    w.command("set separation-weight 0 set alignment-weight 0 set cohesion-weight 0 set leader-weight 0 set noise-amplitude 0 ask turtles [setxy 0 0 set vel-x 1 set vel-y 0] tick-advance 150 set recovery-history [[1 90 \"manual\" 1 1 \"pending\" -1 -1]] evaluate-recovery repeat 60 [go]");
    check("recovered".equals(String.valueOf(w.report("recovery-status"))),"Stable fixture must complete recovery");
    check(Math.abs(n(w,"recovery-time")-4)<1e-9,"Recovery must include 2s disruption PLUS 2s stable window since switch, not always 2s");
   }else if(test.equals("bounded-nonwrapping-world")){
    w.command("ask turtle 5 [setxy 59 0] ask turtle 6 [setxy -59 0]");
    check(Math.abs(n(w,"[distance turtle 6] of turtle 5")-118)<1e-9,"Opposite boundaries must not be neighbors via toroidal wrapping");
   }else if(test.equals("metrics-do-not-change-trajectory")){
    w.command("set seed-value 42 setup repeat 120 [go]");
    String before=String.valueOf(w.report("map [b -> (list [xcor] of b [ycor] of b [vel-x] of b [vel-y] of b)] sort turtles"));
    w.command("setup repeat 120 [repeat 4 [let measured-distance assigned-leader-distance] go]");
    String observed=String.valueOf(w.report("map [b -> (list [xcor] of b [ycor] of b [vel-x] of b [vel-y] of b)] sort turtles"));
    check(before.equals(observed),"Reading metrics must not consume simulation RNG or change the trajectory");
   }else if(test.equals("handover-after-cross-role-promotions")){
    w.command("foreach [9 14 19 24 29] [bird-id -> promote-bird bird-id 0] manual-handover");
    check(n(w,"leader-count")==5,"Switch-all must work even when a role temporarily has no followers");
    check(n(w,"length remove-duplicates [role-id] of turtles with [is-leader?]")==5,"Switch-all must retain five distinct roles");
   }else if(test.equals("baseline-window-uses-time-not-row-count")){
    w.command("repeat 120 [go] manual-handover repeat 7 [go] manual-handover");
    check("pending".equals(String.valueOf(w.report("recovery-status"))),"Extra handover samples must not hide an available 3-second pre-switch baseline");
   }else if(test.equals("flocking-control-preserves-handover-schedule")){
    w.command("set warmup-seconds 2 set handover-interval-seconds 5 set auto-handover? true setup repeat 60 [go] set alignment-weight 2 go repeat 149 [go]");
    check(n(w,"ticks")==210 && n(w,"handover-count")==1,"Changing alignment must not silently postpone the scheduled first handover at 7s");
   }else if(test.equals("samples-retain-settings-and-original-seed")){
    w.command("set seed-value 42 setup repeat 6 [go] set seed-value 99 set alignment-weight 2 repeat 6 [go]");
    check(n(w,"length first time-series-history")==23,"Every sample must retain run seed, leader IDs, handover count, settings, and within-group alignment");
    check(n(w,"item 5 first time-series-history")==42,"Changing seed control mid-run must not rewrite the original run seed");
    check(n(w,"item 9 first time-series-history")==99,"Requested seed control must be retained separately for reproducibility");
    check(n(w,"item 13 first time-series-history")==2 && n(w,"item 13 last time-series-history")==1,"Live settings must be sampled without rewriting old samples");
   }else throw new IllegalArgumentException(test);
   System.out.println("PASS "+test);
  }finally{w.dispose();}
 }
}
