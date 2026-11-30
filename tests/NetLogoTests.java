import org.nlogo.headless.HeadlessWorkspace;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Arrays;
import java.util.List;

/** Real-runtime contract tests for FlockLab.nlogo. */
public final class NetLogoTests {
  private static void check(boolean ok, String message) {
    if (!ok) throw new AssertionError(message);
  }

  private static double number(HeadlessWorkspace w, String expr) throws Exception {
    return ((Number) w.report(expr)).doubleValue();
  }

  private static void setupFiveLeaders(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      check(number(w, "population") == 140,
          "native interface must initialize the documented 140-bird default");
      check(number(w, "handover-interval-seconds") == 15,
          "native interval chooser must default to 15 seconds");
      w.command("set population 30 set seed-value 417 setup");
      check(number(w, "count turtles with [is-leader?]") == 5,
          "setup must create exactly five leaders");
      check(number(w, "length remove-duplicates [role-id] of turtles with [is-leader?]") == 5,
          "setup leaders must occupy five distinct roles");
      check(number(w, "count turtles") == 30, "setup must honor population");
    } finally {
      w.dispose();
    }
  }

  private static void handoverContinuity(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 417 setup");
      String xBefore = String.valueOf(w.report("map [bird -> [xcor] of bird] sort turtles"));
      String yBefore = String.valueOf(w.report("map [bird -> [ycor] of bird] sort turtles"));
      String vxBefore = String.valueOf(w.report("map [bird -> [vel-x] of bird] sort turtles"));
      String vyBefore = String.valueOf(w.report("map [bird -> [vel-y] of bird] sort turtles"));
      w.command("manual-handover");
      check(String.valueOf(w.report("map [bird -> [xcor] of bird] sort turtles")).equals(xBefore),
          "handover must not teleport birds");
      check(String.valueOf(w.report("map [bird -> [ycor] of bird] sort turtles")).equals(yBefore),
          "handover must preserve every bird's position");
      check(String.valueOf(w.report("map [bird -> [vel-x] of bird] sort turtles")).equals(vxBefore),
          "handover must preserve every bird's x velocity");
      check(String.valueOf(w.report("map [bird -> [vel-y] of bird] sort turtles")).equals(vyBefore),
          "handover must preserve every bird's y velocity");
      check(number(w, "count turtles with [is-leader?]") == 5,
          "handover must retain exactly five leaders");
      check(number(w, "length remove-duplicates [role-id] of turtles with [is-leader?]") == 5,
          "handover must retain one leader in each role");
      check(number(w, "count turtles with [is-leader? and who < 5]") == 0,
          "new leaders must not be previous leaders");
      check(number(w, "handover-count") == 1, "manual handover count must increment once");
    } finally {
      w.dispose();
    }
  }

  private static void fixedStepMotion(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 71 setup go");
      check(number(w, "ticks") == 1, "one go must advance exactly one integer tick");
      check(number(w, "mean [sqrt (vel-x ^ 2 + vel-y ^ 2)] of turtles") > 0,
          "flock integration must produce finite nonzero motion");
    } finally {
      w.dispose();
    }
  }

  private static void exactAutoSchedule(String model) throws Exception {
    for (int interval : new int[] {5, 15, 30}) {
      HeadlessWorkspace w = HeadlessWorkspace.newInstance();
      try {
        w.open(model);
        w.command("set population 30 set seed-value 29 set handover-interval-seconds " + interval
            + " set warmup-seconds 2 set auto-handover? true setup");
        int firstTarget = (2 + interval) * 30;
        w.command("repeat " + (firstTarget - 1) + " [ go ]");
        check(number(w, "handover-count") == 0,
            interval + "-second schedule must not fire early");
        w.command("go");
        check(number(w, "ticks") == firstTarget, "scheduler must use integer target ticks");
        check(number(w, "handover-count") == 1,
            interval + "-second handover must fire at warmup plus interval");
        w.command("repeat " + (interval * 30 - 1) + " [ go ]");
        check(number(w, "handover-count") == 1, "next handover must use interval ticks");
        w.command("go");
        check(number(w, "handover-count") == 2, "recurring handovers must not drift");
        w.command("manual-handover");
        check(number(w, "handover-count") == 3, "manual switch must be counted once");
        w.command("repeat " + (interval * 30 - 1) + " [ go ]");
        check(number(w, "handover-count") == 3,
            "manual switch must restart the next interval from its own tick");
        w.command("go");
        check(number(w, "handover-count") == 4,
            "automatic schedule after manual switch must fire at exact interval ticks");
      } finally {
        w.dispose();
      }
    }
  }

  private static void configurationReschedule(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 29 set handover-interval-seconds 5"
          + " set warmup-seconds 2 set auto-handover? false setup repeat 30 [go]"
          + " set handover-interval-seconds 15 set auto-handover? true go");
      check("configuration-change".equals(String.valueOf(w.report("item 2 first events-history"))),
          "changing mode and interval must create a configuration event");
      check(number(w, "item 0 first events-history") == 30,
          "configuration event must retain the exact change tick");
      w.command("repeat 508 [go]");
      check(number(w, "ticks") == 539 && number(w, "handover-count") == 0,
          "new warmup-plus-interval schedule must not fire early");
      w.command("go");
      check(number(w, "ticks") == 540 && number(w, "handover-count") == 1,
          "changed settings must schedule at the exact integer target tick");
      check(number(w, "leader-count") == 5,
          "configuration-triggered automatic handover must keep five leaders");
    } finally {
      w.dispose();
    }
  }

  private static void singlePromotion(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 113 setup promote-bird 6 2");
      check(number(w, "leader-count") == 5, "promotion must leave five leaders");
      check(number(w, "length remove-duplicates [role-id] of turtles with [is-leader?]") == 5,
          "promotion must preserve one leader for each role");
      check(number(w, "count turtles with [is-leader? and role-id = 2 and who = 6]") == 1,
          "requested follower must become the role-2 leader");
      check(number(w, "count turtles with [not is-leader? and role-id = 2 and who = 2]") == 1,
          "old role-2 leader must remain in role 2 as a follower");
      check(number(w, "count turtles with [is-leader? and role-id != 2]") == 4,
          "other roles must retain their leaders");
      check(number(w, "handover-count") == 1, "single promotion is one handover event");
    } finally {
      w.dispose();
    }
  }

  private static void livePopulationResize(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 29 setup set population 47 go");
      check(number(w, "count turtles") == 47, "population increase must apply on the next step");
      check(number(w, "leader-count") == 5, "population increase must preserve five leaders");
      check(number(w, "count turtles with [is-leader? and who < 5]") == 5,
          "population increase must not replace leaders");
      w.command("set population 30 go");
      check(number(w, "count turtles") == 30, "population decrease must apply on the next step");
      check(number(w, "leader-count") == 5, "population decrease must remove followers only");
    } finally {
      w.dispose();
    }
  }

  private static void presetsPreserveSeed(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 129 setup");
      String seedBefore = String.valueOf(w.report("seed-value"));
      w.command("apply-close");
      check(String.valueOf(w.report("seed-value")).equals(seedBefore),
          "preset must not silently change the seed");
      check(number(w, "formation-radius") == 3, "Close preset must set close formation radius");
      w.command("setup repeat 60 [go]");
      String closeTrajectory = String.valueOf(w.report("map [bird -> [xcor] of bird] sort turtles"));
      w.command("apply-loose setup repeat 60 [go]");
      check(String.valueOf(w.report("seed-value")).equals(seedBefore),
          "Loose preset must preserve the explicit seed");
      String looseTrajectory = String.valueOf(w.report("map [bird -> [xcor] of bird] sort turtles"));
      check(!closeTrajectory.equals(looseTrajectory), "different presets must affect the trajectory");
    } finally {
      w.dispose();
    }
  }

  private static void fullCsvExport(String model) throws Exception {
    Path scratch = Paths.get(System.getenv().getOrDefault("TMPDIR",
        System.getProperty("user.home") + "/.hermes/cache/scratch"));
    Files.createDirectories(scratch);
    Path directory = Files.createTempDirectory(scratch, "flocklab-export-");
    String prefix = directory.resolve("runA").toString();
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 87 setup repeat 12 [go] manual-handover set export-prefix \"" + prefix + "\" export-history");
      Path timeseries = directory.resolve("runA_timeseries.csv");
      Path events = directory.resolve("runA_events.csv");
      Path recovery = directory.resolve("runA_recovery.csv");
      Path metadata = directory.resolve("runA_metadata.csv");
      check(Files.exists(timeseries) && Files.exists(events) && Files.exists(recovery) && Files.exists(metadata),
          "export must create full history, events, recovery and run metadata files");
      List<String> rows = Files.readAllLines(timeseries);
      check(rows.size() >= 4 && rows.get(0).contains("global_alignment") && rows.get(0).contains("within_group_alignment"),
          "timeseries CSV must include header and sampled metrics");
      String[] finalSample = rows.get(rows.size() - 1).split(",", -1);
      check(finalSample.length == 23 && finalSample[0].equals("12")
          && Math.abs(Double.parseDouble(finalSample[1]) - 0.4) < 1e-9,
          "timeseries readback must preserve the latest tick and time");
      List<String> eventRows = Files.readAllLines(events);
      check(eventRows.stream().filter(row -> row.contains("manual-handover")).count() == 5,
          "events CSV must retain the five before/after role handovers");
      java.util.Set<Integer> eventRoles = new java.util.HashSet<>();
      for (String row : eventRows) {
        if (!row.contains("manual-handover")) continue;
        String[] fields = row.split(",", -1);
        check(fields.length == 7, "event CSV must expose all seven event columns");
        eventRoles.add(Integer.parseInt(fields[3]));
        check(Integer.parseInt(fields[4]) < 5 && Integer.parseInt(fields[5]) >= 5,
            "manual event must contain old and new leader IDs");
      }
      check(eventRoles.size() == 5, "CSV must retain one event for each of five roles");
      String recoveryText = Files.readString(recovery);
      check(recoveryText.contains("insufficient-baseline"),
          "recovery CSV must preserve its status");
      String metadataText = Files.readString(metadata);
      check(metadataText.contains("87"), "metadata must include the explicit seed");
      for (String key : new String[] {"max_speed", "max_acceleration", "separation_weight",
          "alignment_weight", "cohesion_weight", "leader_weight", "perception_radius",
          "formation_radius", "noise_amplitude", "auto_handover", "handover_interval_seconds",
          "warmup_seconds", "fixed_timestep_seconds"}) {
        check(metadataText.contains(key), "metadata must include parameter " + key);
      }
      byte[] before = Files.readAllBytes(timeseries);
      boolean rejected = false;
      try {
        w.command("export-history");
      } catch (Exception ex) {
        rejected = ex.getMessage() != null && ex.getMessage().toLowerCase().contains("already exists");
      }
      check(rejected, "re-exporting an existing prefix must be rejected clearly");
      check(Arrays.equals(before, Files.readAllBytes(timeseries)), "failed export must not overwrite data");
    } finally {
      w.dispose();
    }
  }

  private static void recoveryStates(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 31 setup repeat 50 [go]");

      w.command("manual-handover");
      check("insufficient-baseline".equals(String.valueOf(w.report("recovery-status"))),
          "handover before three seconds must be insufficient-baseline");
    } finally {
      w.dispose();
    }

    w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 31 setup repeat 186 [go]");

      w.command("manual-handover");



      check("pending".equals(String.valueOf(w.report("recovery-status"))),
          "handover with a baseline must start pending");
      w.command("repeat 30 [go] manual-handover");
      check("censored".equals(String.valueOf(w.report("item 5 item 1 recovery-history"))),
          "a new switch must censor the unresolved previous recovery");
    } finally {
      w.dispose();
    }

    w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 31 setup set separation-weight 0 set alignment-weight 0 set cohesion-weight 0 set leader-weight 0 set noise-amplitude 0 ask turtles [setxy 0 0 set vel-x 1 set vel-y 0] repeat 186 [go] manual-handover repeat 60 [go]");
      check("recovered".equals(String.valueOf(w.report("recovery-status"))),
          "stable alignment and leader distance for two seconds must recover");
      check(Math.abs(number(w, "recovery-time") - 2.0) < 1e-9,
          "recovery time must measure the complete stable window");
    } finally {
      w.dispose();
    }
  }

  private static String trajectory(String model, int seed, int steps) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value " + seed + " setup repeat " + steps + " [go]");
      return w.report("map [bird -> [xcor] of bird] sort turtles") + "|"
          + w.report("map [bird -> [ycor] of bird] sort turtles") + "|"
          + w.report("map [bird -> [vel-x] of bird] sort turtles") + "|"
          + w.report("map [bird -> [vel-y] of bird] sort turtles");
    } finally {
      w.dispose();
    }
  }

  private static void deterministicSeed(String model) throws Exception {
    String first = trajectory(model, 417, 120);
    String repeat = trajectory(model, 417, 120);
    String different = trajectory(model, 418, 120);
    check(first.equals(repeat), "matched seed and settings must reproduce the trajectory");
    check(!first.equals(different), "different seeds must produce different trajectories");
  }

  private static void fullHistoryRetention(String model) throws Exception {
    Path scratch = Paths.get(System.getenv().getOrDefault("TMPDIR",
        System.getProperty("user.home") + "/.hermes/cache/scratch"));
    Files.createDirectories(scratch);
    Path directory = Files.createTempDirectory(scratch, "flocklab-10m-export-");
    String prefix = directory.resolve("long-run").toString();
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 417 set export-prefix \"" + prefix
          + "\" setup repeat 18600 [go] export-history");
      check(number(w, "length time-series-history") == 3101,
          "620-second run must retain all 0.2-second samples plus setup sample");
      check(number(w, "item 0 first time-series-history") == 18600,
          "history newest record must reach the final integer tick");
      check(number(w, "item 0 last time-series-history") == 0,
          "history must retain the setup sample");
      List<String> rows = Files.readAllLines(directory.resolve("long-run_timeseries.csv"));
      check(rows.size() == 3102, "620-second CSV must contain header and every retained sample");
      check(rows.get(1).split(",", 2)[0].equals("0"),
          "export must include the setup sample at tick zero");
      check(rows.get(rows.size() - 1).startsWith("18600,"),
          "export must include the final tick at 620 seconds");
      check(Files.readString(directory.resolve("long-run_events.csv")).contains("run-start"),
          "long-run event export must preserve run-start");
      check(Files.readString(directory.resolve("long-run_metadata.csv")).contains("fixed_timestep_seconds,1/30"),
          "long-run metadata must retain the fixed timestep");
    } finally {
      w.dispose();
    }
  }

  private static void finiteCapsAndBounds(String model) throws Exception {
    HeadlessWorkspace w = HeadlessWorkspace.newInstance();
    try {
      w.open(model);
      w.command("set population 30 set seed-value 417 set max-speed 1.2 set max-acceleration 8"
          + " set noise-amplitude 0.3 setup repeat 3000 [go]");
      check(number(w, "max [sqrt (vel-x ^ 2 + vel-y ^ 2)] of turtles") <= 1.20000001,
          "all birds must obey the configured speed cap");
      check(number(w, "min [xcor] of turtles") >= number(w, "min-pxcor")
          && number(w, "max [xcor] of turtles") <= number(w, "max-pxcor")
          && number(w, "min [ycor] of turtles") >= number(w, "min-pycor")
          && number(w, "max [ycor] of turtles") <= number(w, "max-pycor"),
          "all birds must remain inside the bounded world");
      check(number(w, "count turtles with [not (xcor = xcor and ycor = ycor and vel-x = vel-x and vel-y = vel-y)]") == 0,
          "positions and velocities must remain finite");
    } finally {
      w.dispose();
    }
  }

  public static void main(String[] args) throws Exception {
    String model = args[0];
    String selected = args.length > 1 ? args[1] : "setup-five-leaders";
    if (selected.equals("setup-five-leaders")) setupFiveLeaders(model);
    else if (selected.equals("handover-continuity")) handoverContinuity(model);
    else if (selected.equals("fixed-step-motion")) fixedStepMotion(model);
    else if (selected.equals("exact-auto-schedule")) exactAutoSchedule(model);
    else if (selected.equals("configuration-reschedule")) configurationReschedule(model);
    else if (selected.equals("single-promotion")) singlePromotion(model);
    else if (selected.equals("live-population-resize")) livePopulationResize(model);
    else if (selected.equals("presets-preserve-seed")) presetsPreserveSeed(model);
    else if (selected.equals("recovery-states")) recoveryStates(model);
    else if (selected.equals("full-csv-export")) fullCsvExport(model);
    else if (selected.equals("deterministic-seed")) deterministicSeed(model);
    else if (selected.equals("full-history-retention")) fullHistoryRetention(model);
    else if (selected.equals("finite-caps-bounds")) finiteCapsAndBounds(model);
    else throw new IllegalArgumentException("unknown test: " + selected);
    System.out.println("PASS " + selected);
  }
}
