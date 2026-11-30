import org.nlogo.headless.HeadlessWorkspace;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.List;

/** Runs the same explicit seeds under the 5/15/30-second scheduler settings. */
public final class ExperimentRunner {
  private static double number(HeadlessWorkspace workspace, String reporter) throws Exception {
    return ((Number) workspace.report(reporter)).doubleValue();
  }

  private static String logoString(String value) {
    return value.replace("\\", "\\\\").replace("\"", "\\\"");
  }

  public static void main(String[] args) throws Exception {
    if (args.length < 5 || args.length > 7) {
      throw new IllegalArgumentException("usage: ExperimentRunner MODEL OUTPUT_DIR SEEDS_CSV DURATION_SECONDS POPULATION [INTERVALS_CSV] [PRESET]");
    }
    Path model = Paths.get(args[0]).toAbsolutePath();
    Path output = Paths.get(args[1]).toAbsolutePath();
    Files.createDirectories(output);
    String[] seedParts = args[2].split(",");
    int durationSeconds = Integer.parseInt(args[3]);
    int population = Integer.parseInt(args[4]);
    if (durationSeconds <= 0 || population < 30 || population > 300) {
      throw new IllegalArgumentException("duration must be positive; population must be 30..300");
    }
    String[] intervalParts = (args.length >= 6 ? args[5] : "5,15,30").split(",");
    int[] intervals = new int[intervalParts.length];
    for (int i = 0; i < intervalParts.length; i++) {
      intervals[i] = Integer.parseInt(intervalParts[i].trim());
    }
    String preset = (args.length >= 7 ? args[6] : "balanced").trim().toLowerCase();
    String presetCmd;
    if (preset.equals("balanced")) {
      presetCmd = "apply-balanced";
    } else if (preset.equals("close")) {
      presetCmd = "apply-close";
    } else if (preset.equals("loose")) {
      presetCmd = "apply-loose";
    } else {
      throw new IllegalArgumentException("preset must be balanced, close, or loose: " + preset);
    }
    Path summary = output.resolve("matched-seed-summary.csv");
    if (Files.exists(summary)) throw new IllegalStateException("summary already exists: " + summary);
    for (String seedPart : seedParts) {
      int seed = Integer.parseInt(seedPart.trim());
      for (int interval : intervals) {
        String prefix = output.resolve("interval-" + interval + "-seed-" + seed).toString();
        for (String suffix : new String[] {"_timeseries.csv", "_events.csv", "_recovery.csv", "_metadata.csv"}) {
          Path target = Paths.get(prefix + suffix);
          if (Files.exists(target)) throw new IllegalStateException("export target already exists: " + target);
        }
      }
    }
    List<String> rows = new ArrayList<>();
    rows.add("seed,preset,interval_seconds,population,duration_seconds,ticks,handover_count,global_alignment,within_group_alignment,mean_assigned_leader_distance,average_speed,recovery_status,recovery_time_seconds");
    for (String seedPart : seedParts) {
      int seed = Integer.parseInt(seedPart.trim());
      for (int interval : intervals) {
        String prefix = output.resolve("interval-" + interval + "-seed-" + seed).toString();
        HeadlessWorkspace workspace = HeadlessWorkspace.newInstance();
        try {
          workspace.open(model.toString());
          int ticks = durationSeconds * 30;
          String command = presetCmd
              + " set population " + population
              + " set seed-value " + seed
              + " set max-speed 3.5 set max-acceleration 4"
              + " set handover-interval-seconds " + interval
              + " set warmup-seconds 20 set auto-handover? true"
              + " set export-prefix \"" + logoString(prefix) + "\""
              + " setup repeat " + ticks + " [go] export-history";
          workspace.command(command);
          int actualTicks = (int) Math.round(number(workspace, "ticks"));
          int handovers = (int) Math.round(number(workspace, "handover-count"));
          String recovery = String.valueOf(workspace.report("recovery-status"));
          double recoveryTime = number(workspace, "recovery-time");
          String row = seed + "," + preset + "," + interval + "," + population + "," + durationSeconds + ","
              + actualTicks + "," + handovers + "," + number(workspace, "global-alignment") + ","
              + number(workspace, "within-group-alignment") + ","
              + number(workspace, "assigned-leader-distance") + "," + number(workspace, "average-speed") + ","
              + recovery + "," + recoveryTime;
          rows.add(row);
          System.out.println("RUN " + row);
        } finally {
          workspace.dispose();
        }
      }
    }
    Files.write(summary, rows);
    System.out.println("SUMMARY " + summary);
  }
}
