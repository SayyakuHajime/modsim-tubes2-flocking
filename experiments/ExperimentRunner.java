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
    if (args.length != 5) {
      throw new IllegalArgumentException("usage: ExperimentRunner MODEL OUTPUT_DIR SEEDS_CSV DURATION_SECONDS POPULATION");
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
    Path summary = output.resolve("matched-seed-summary.csv");
    if (Files.exists(summary)) throw new IllegalStateException("summary already exists: " + summary);
    int[] intervals = {5, 15, 30};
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
    rows.add("seed,interval_seconds,population,duration_seconds,ticks,handover_count,global_alignment,mean_assigned_leader_distance,average_speed,recovery_status,recovery_time_seconds");
    for (String seedPart : seedParts) {
      int seed = Integer.parseInt(seedPart.trim());
      for (int interval : intervals) {
        String prefix = output.resolve("interval-" + interval + "-seed-" + seed).toString();
        HeadlessWorkspace workspace = HeadlessWorkspace.newInstance();
        try {
          workspace.open(model.toString());
          int ticks = durationSeconds * 30;
          String command = "set population " + population
              + " set seed-value " + seed
              + " set max-speed 3.5 set max-acceleration 4"
              + " set separation-weight 1.8 set alignment-weight 1.0"
              + " set cohesion-weight 0.8 set leader-weight 1.4"
              + " set perception-radius 9 set formation-radius 6 set noise-amplitude 0.08"
              + " set handover-interval-seconds " + interval
              + " set warmup-seconds 20 set auto-handover? true"
              + " set export-prefix \"" + logoString(prefix) + "\""
              + " setup repeat " + ticks + " [go] export-history";
          workspace.command(command);
          int actualTicks = (int) Math.round(number(workspace, "ticks"));
          int handovers = (int) Math.round(number(workspace, "handover-count"));
          String recovery = String.valueOf(workspace.report("recovery-status"));
          double recoveryTime = number(workspace, "recovery-time");
          String row = seed + "," + interval + "," + population + "," + durationSeconds + ","
              + actualTicks + "," + handovers + "," + number(workspace, "global-alignment") + ","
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
