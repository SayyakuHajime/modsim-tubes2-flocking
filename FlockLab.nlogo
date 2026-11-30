extensions [csv]
globals [handover-count next-handover-tick actual-population events-history last-parameter-snapshot time-series-history recovery-history run-seed]
turtles-own [is-leader? role-id vel-x vel-y next-vx next-vy]

to setup
  let requested-population population
  let requested-seed seed-value
  if not is-string? export-prefix [ set export-prefix "flocklab-run" ]
  let saved-export-prefix export-prefix
  if not is-boolean? auto-handover? [ set auto-handover? false ]
  let saved-speed max-speed
  let saved-acceleration max-acceleration
  let saved-separation separation-weight
  let saved-alignment alignment-weight
  let saved-cohesion cohesion-weight
  let saved-leader leader-weight
  let saved-perception perception-radius
  let saved-formation formation-radius
  let saved-noise noise-amplitude
  let saved-interval handover-interval-seconds
  let saved-warmup warmup-seconds
  let saved-auto auto-handover?
  clear-all
  set population requested-population
  set seed-value requested-seed
  set export-prefix saved-export-prefix
  set max-speed saved-speed
  set max-acceleration saved-acceleration
  set separation-weight saved-separation
  set alignment-weight saved-alignment
  set cohesion-weight saved-cohesion
  set leader-weight saved-leader
  set perception-radius saved-perception
  set formation-radius saved-formation
  set noise-amplitude saved-noise
  set handover-interval-seconds saved-interval
  set warmup-seconds saved-warmup
  set auto-handover? saved-auto
  set run-seed requested-seed
  random-seed run-seed
  set handover-count 0
  set next-handover-tick -1
  set actual-population population
  set events-history []
  set time-series-history []
  set recovery-history []
  set last-parameter-snapshot []
  create-turtles 5 [
    set is-leader? true
    set role-id who
    initialize-bird
    set color item role-id [red orange yellow green blue]
    set label (word "L" (role-id + 1))
    set size 2.2
    setxy (sin (role-id * 72) * 5) (cos (role-id * 72) * 5)
  ]
  create-turtles (population - 5) [
    set is-leader? false
    set role-id ((who - 5) mod 5)
    initialize-bird
    set color (item role-id [red orange yellow green blue] - 2)
    set size 1.1
    setxy random-xcor random-ycor
  ]
  reset-ticks
  set last-parameter-snapshot parameter-signature
  ifelse auto-handover?
    [ set next-handover-tick (warmup-ticks + interval-ticks) ]
    [ set next-handover-tick -1 ]
  record-event "run-start" -1 -1 -1 (word "seed=" seed-value)
  record-sample
end

to initialize-bird
  let initial-heading random 360
  let initial-speed (0.5 + random-float 1.0)
  set heading initial-heading
  set vel-x (sin initial-heading * initial-speed)
  set vel-y (cos initial-heading * initial-speed)
  set next-vx vel-x
  set next-vy vel-y
end

to go
  resize-population
  record-parameter-changes
  update-flock
  tick
  if ticks mod 6 = 0 [ record-sample ]
  if auto-handover? and ticks >= next-handover-tick [
    perform-handover "auto"
    set next-handover-tick (next-handover-tick + interval-ticks)
  ]
  evaluate-recovery
end

to resize-population
  let target-population max (list 5 (round population))
  if target-population != population [ set population target-population ]
  if target-population > count turtles [
    repeat (target-population - count turtles) [
      let assigned-role least-populated-role
      create-turtles 1 [
        set is-leader? false
        set role-id assigned-role
        initialize-bird
        set color (item role-id [red orange yellow green blue] - 2)
        set size 1.1
        setxy random-xcor random-ycor
      ]
    ]
  ]
  if target-population < count turtles [
    repeat (count turtles - target-population) [
      let victim max-one-of turtles with [not is-leader?] [who]
      if victim != nobody [ ask victim [ die ] ]
    ]
  ]
  if count turtles != actual-population [
    let previous-population actual-population
    set actual-population count turtles
    record-event "population-resize" -1 previous-population actual-population "requested population applied"
  ]
end

to-report least-populated-role
  let best-role 0
  let best-count count turtles with [role-id = 0]
  foreach (range 1 5) [ role ->
    let role-count count turtles with [role-id = role]
    if role-count < best-count [
      set best-role role
      set best-count role-count
    ]
  ]
  report best-role
end

to update-flock
  ask turtles [compute-next-velocity]
  ask turtles [
    set vel-x next-vx
    set vel-y next-vy
    setxy (clamp (xcor + vel-x / 30) min-pxcor max-pxcor)
          (clamp (ycor + vel-y / 30) min-pycor max-pycor)
    if (abs vel-x + abs vel-y) > 0 [ set heading atan vel-x vel-y ]
  ]
end

to compute-next-velocity
  let dt (1 / 30)
  let nearby other turtles in-radius perception-radius
  let separation-x 0
  let separation-y 0
  let alignment-x 0
  let alignment-y 0
  let cohesion-x 0
  let cohesion-y 0
  if any? nearby [
    let inv-sqrt-n (1 / sqrt (count nearby))
    set separation-x (sum [((xcor - [xcor] of myself) / ((xcor - [xcor] of myself) ^ 2 + (ycor - [ycor] of myself) ^ 2 + 0.1))] of nearby * inv-sqrt-n)
    set separation-y (sum [((ycor - [ycor] of myself) / ((xcor - [xcor] of myself) ^ 2 + (ycor - [ycor] of myself) ^ 2 + 0.1))] of nearby * inv-sqrt-n)
    set alignment-x (mean [vel-x] of nearby - vel-x)
    set alignment-y (mean [vel-y] of nearby - vel-y)
    set cohesion-x (mean [xcor] of nearby - xcor)
    set cohesion-y (mean [ycor] of nearby - ycor)
  ]
  let target-x 0
  let target-y 0
  ifelse is-leader? [
    let center-x (sin (ticks * 0.16) * 26)
    let center-y (cos (ticks * 0.22) * 14)
    let phase (role-id * 72 + ticks * 0.25)
    set target-x (center-x + sin phase * 18)
    set target-y (center-y + cos phase * 11)
  ] [
    let own-role role-id
    let assigned-leader one-of turtles with [is-leader? and role-id = own-role]
    let offset-angle ((who * 137.5) mod 360)
    set target-x ([xcor] of assigned-leader + sin offset-angle * formation-radius * 0.55)
    set target-y ([ycor] of assigned-leader + cos offset-angle * formation-radius * 0.55)
  ]
  let leader-dx (target-x - xcor)
  let leader-dy (target-y - ycor)
  let leader-dist sqrt (leader-dx ^ 2 + leader-dy ^ 2)
  let leader-x 0
  let leader-y 0
  if leader-dist > 0 [
    ; Smoothly saturate leader steering beyond formation-radius
    ; so separation, alignment, and cohesion remain effective during long-range re-aggregation.
    let pull-scale (min (list 3.0 (leader-dist / max (list 1 formation-radius) * 2.0)))
    set leader-x (leader-dx / leader-dist * pull-scale)
    set leader-y (leader-dy / leader-dist * pull-scale)
  ]
  ; Neighbor deltas point toward neighbors: negate them for repulsion.
  let acceleration-x (0 - separation-weight * separation-x + alignment-weight * alignment-x + cohesion-weight * cohesion-x + leader-weight * leader-x)
  let acceleration-y (0 - separation-weight * separation-y + alignment-weight * alignment-y + cohesion-weight * cohesion-y + leader-weight * leader-y)
  set acceleration-x (acceleration-x + (random-float (2 * noise-amplitude) - noise-amplitude))
  set acceleration-y (acceleration-y + (random-float (2 * noise-amplitude) - noise-amplitude))
  if xcor > max-pxcor - 4 [ set acceleration-x (acceleration-x - 2) ]
  if xcor < min-pxcor + 4 [ set acceleration-x (acceleration-x + 2) ]
  if ycor > max-pycor - 4 [ set acceleration-y (acceleration-y - 2) ]
  if ycor < min-pycor + 4 [ set acceleration-y (acceleration-y + 2) ]
  let acceleration-magnitude sqrt (acceleration-x ^ 2 + acceleration-y ^ 2)
  if acceleration-magnitude > max-acceleration and acceleration-magnitude > 0 [
    set acceleration-x (acceleration-x * max-acceleration / acceleration-magnitude)
    set acceleration-y (acceleration-y * max-acceleration / acceleration-magnitude)
  ]
  let candidate-x (vel-x + acceleration-x * dt)
  let candidate-y (vel-y + acceleration-y * dt)
  let candidate-speed sqrt (candidate-x ^ 2 + candidate-y ^ 2)
  if candidate-speed > max-speed and candidate-speed > 0 [
    set candidate-x (candidate-x * max-speed / candidate-speed)
    set candidate-y (candidate-y * max-speed / candidate-speed)
  ]
  set next-vx candidate-x
  set next-vy candidate-y
end

to-report clamp [value lower upper]
  report max (list lower (min (list upper value)))
end

to-report simulation-time
  report ticks / 30
end

to-report average-speed
  if not any? turtles [ report 0 ]
  report mean (map [bird -> sqrt (([vel-x] of bird) ^ 2 + ([vel-y] of bird) ^ 2)] sort turtles)
end

to-report global-alignment
  if not any? turtles [ report 0 ]
  let birds sort turtles
  let total-speed sum (map [bird -> sqrt (([vel-x] of bird) ^ 2 + ([vel-y] of bird) ^ 2)] birds)
  if total-speed = 0 [ report 0 ]
  let sum-x sum (map [bird -> [vel-x] of bird] birds)
  let sum-y sum (map [bird -> [vel-y] of bird] birds)
  report (sqrt (sum-x ^ 2 + sum-y ^ 2) / total-speed)
end

to-report group-alignment [role]
  let members sort turtles with [role-id = role]
  if empty? members [ report 0 ]
  let total-speed sum (map [bird -> sqrt (([vel-x] of bird) ^ 2 + ([vel-y] of bird) ^ 2)] members)
  if total-speed = 0 [ report 0 ]
  let sum-x sum (map [bird -> [vel-x] of bird] members)
  let sum-y sum (map [bird -> [vel-y] of bird] members)
  report (sqrt (sum-x ^ 2 + sum-y ^ 2) / total-speed)
end

to-report within-group-alignment
  let active-roles filter [role -> any? turtles with [role-id = role]] range 5
  if empty? active-roles [ report 0 ]
  report mean (map [role -> group-alignment role] active-roles)
end

to-report my-leader-distance
  let own-role role-id
  let assigned-leader first sort turtles with [is-leader? and role-id = own-role]
  report distance assigned-leader
end

to-report assigned-leader-distance
  let followers sort turtles with [not is-leader?]
  if empty? followers [ report 0 ]
  report mean (map [bird -> [my-leader-distance] of bird] followers)
end

to-report recovery-status
  if empty? recovery-history [ report "none" ]
  report item 5 first recovery-history
end

to-report recovery-time
  if empty? recovery-history [ report -1 ]
  if item 5 first recovery-history != "recovered" [ report -1 ]
  report item 7 first recovery-history
end

to record-sample
  let ids map [role -> [who] of first sort turtles with [is-leader? and role-id = role]] range 5
  let row lput within-group-alignment (sentence (list ticks (ticks / 30) global-alignment assigned-leader-distance average-speed run-seed handover-count (word ids)) parameter-signature)
  ifelse empty? time-series-history
    [ set time-series-history fput row time-series-history ]
    [ ifelse item 0 first time-series-history = ticks
        [ set time-series-history replace-item 0 time-series-history row ]
        [ set time-series-history fput row time-series-history ] ]
  evaluate-recovery
end

to start-recovery [event-type]
  if not empty? recovery-history [
    let previous first recovery-history
    if item 5 previous = "pending" [
      set recovery-history replace-item 0 recovery-history (replace-item 5 previous "censored")
    ]
  ]
  let baseline-alignment -1
  let baseline-distance -1
  let status "insufficient-baseline"
  if ticks >= 90 and not empty? time-series-history [
    ; Select by tick, not a fixed row count: manual events add extra samples.
    ; Exclude the switch tick so post-switch state never leaks into baseline.
    let baseline-samples filter [sample -> item 0 sample >= ticks - 90 and item 0 sample < ticks] time-series-history
    if not empty? baseline-samples and item 0 last time-series-history <= ticks - 90 [
      set baseline-alignment mean (map [sample -> item 2 sample] baseline-samples)
      set baseline-distance mean (map [sample -> item 3 sample] baseline-samples)
      set status "pending"
    ]
  ]

  set recovery-history fput (list handover-count ticks event-type baseline-alignment baseline-distance status -1 -1) recovery-history
end

to evaluate-recovery
  if empty? recovery-history [ stop ]
  let current first recovery-history
  if item 5 current != "pending" [ stop ]
  let baseline-alignment item 3 current
  let baseline-distance item 4 current
  let stable? (global-alignment >= baseline-alignment - 0.05 and assigned-leader-distance <= baseline-distance * 1.10)
  let stable-since item 6 current
  ifelse stable? [
    if stable-since < 0 [ set stable-since ticks ]
    let updated replace-item 6 current stable-since
    if ticks - stable-since >= 60 [
      set updated replace-item 5 updated "recovered"
      set updated replace-item 7 updated ((ticks - item 1 current) / 30)
    ]
    set recovery-history replace-item 0 recovery-history updated
  ] [
    if stable-since >= 0 [ set recovery-history replace-item 0 recovery-history (replace-item 6 current -1) ]
  ]
end

to-report leader-count
  report count turtles with [is-leader?]
end

to-report interval-ticks
  report max (list 1 (round (handover-interval-seconds * 30)))
end

to-report warmup-ticks
  report max (list 0 (round (warmup-seconds * 30)))
end

to-report parameter-signature
  report (list population seed-value max-speed max-acceleration separation-weight alignment-weight cohesion-weight leader-weight perception-radius formation-radius noise-amplitude auto-handover? handover-interval-seconds warmup-seconds)
end

to record-parameter-changes
  let current-signature parameter-signature
  if current-signature != last-parameter-snapshot [
    record-event "configuration-change" -1 -1 -1 (word "old=" last-parameter-snapshot " new=" current-signature)
    let timing-changed? (sublist current-signature 11 14 != sublist last-parameter-snapshot 11 14)
    set last-parameter-snapshot current-signature
    if timing-changed? [
      ifelse auto-handover?
        [ set next-handover-tick (ticks + warmup-ticks + interval-ticks) ]
        [ set next-handover-tick -1 ]
    ]
  ]
end

to record-event [event-type role before-id after-id details]
  set events-history fput (list ticks (ticks / 30) event-type role before-id after-id details) events-history
end

to export-history
  if not is-string? export-prefix [ error "export-prefix must be a text prefix" ]
  if export-prefix = "" [ error "export-prefix cannot be empty" ]
  if not is-list? time-series-history [ error "Run setup before exporting" ]
  record-sample
  let timeseries-path (word export-prefix "_timeseries.csv")
  let events-path (word export-prefix "_events.csv")
  let recovery-path (word export-prefix "_recovery.csv")
  let metadata-path (word export-prefix "_metadata.csv")
  if (file-exists? timeseries-path) or (file-exists? events-path) or (file-exists? recovery-path) or (file-exists? metadata-path) [
    error "Export target already exists; choose a new export-prefix"
  ]
  csv:to-file timeseries-path (fput ["tick" "sim_time_s" "global_alignment" "mean_assigned_leader_distance" "average_speed" "run_seed" "handover_count" "leader_ids" "population" "requested_seed" "max_speed" "max_acceleration" "separation_weight" "alignment_weight" "cohesion_weight" "leader_weight" "perception_radius" "formation_radius" "noise_amplitude" "auto_handover" "handover_interval_seconds" "warmup_seconds" "within_group_alignment"] (reverse time-series-history))
  csv:to-file events-path (fput ["tick" "sim_time_s" "event_type" "role_id" "before_leader_id" "after_leader_id" "details"] (reverse events-history))
  csv:to-file recovery-path (fput ["switch_id" "start_tick" "event_type" "baseline_alignment" "baseline_mean_distance" "status" "stable_start_tick" "recovery_time_s"] (reverse recovery-history))
  let metadata-rows (list
    ["key" "value"]
    (list "seed" run-seed)
    (list "requested_seed_control" seed-value)
    (list "population_final" count turtles)
    (list "max_speed" max-speed)
    (list "max_acceleration" max-acceleration)
    (list "separation_weight" separation-weight)
    (list "alignment_weight" alignment-weight)
    (list "cohesion_weight" cohesion-weight)
    (list "leader_weight" leader-weight)
    (list "perception_radius" perception-radius)
    (list "formation_radius" formation-radius)
    (list "noise_amplitude" noise-amplitude)
    (list "auto_handover" auto-handover?)
    (list "handover_interval_seconds" handover-interval-seconds)
    (list "warmup_seconds" warmup-seconds)
    (list "fixed_timestep_seconds" "1/30")
    (list "sample_interval_seconds" "0.2")
    (list "final_tick" ticks)
    (list "simulation_time_seconds" simulation-time)
    (list "handover_count" handover-count)
    (list "recovery_status_latest" recovery-status)
    (list "recovery_time_latest_seconds" recovery-time)
    (list "recovery_interpretation" "pending at export is right-censored; recovery rule is operational, not biological"))
  csv:to-file metadata-path metadata-rows
end

to apply-balanced
  set separation-weight 1.8
  set alignment-weight 1.0
  set cohesion-weight 0.8
  set leader-weight 1.4
  set perception-radius 9
  set formation-radius 6
  set noise-amplitude 0.08
end

to apply-close
  set separation-weight 2.4
  set alignment-weight 1.4
  set cohesion-weight 1.1
  set leader-weight 2.0
  set perception-radius 8
  set formation-radius 3
  set noise-amplitude 0.04
end

to apply-loose
  set separation-weight 1.2
  set alignment-weight 0.8
  set cohesion-weight 0.6
  set leader-weight 1.0
  set perception-radius 12
  set formation-radius 10
  set noise-amplitude 0.12
end

to manual-handover
  perform-handover "manual"
  ifelse auto-handover?
    [ set next-handover-tick (ticks + interval-ticks) ]
    [ set next-handover-tick -1 ]
end

to promote-selected-bird
  promote-bird promotion-bird-id promotion-role
end

to promote-bird [target-id target-role]
  if target-role != round target-role or target-role < 0 or target-role > 4 [
    error "role must be an integer from 0 through 4"
  ]
  let promoted turtle target-id
  if promoted = nobody [ error "bird ID does not exist" ]
  if [is-leader?] of promoted [ error "choose a follower, not a current leader" ]
  let previous-leader one-of turtles with [is-leader? and role-id = target-role]
  let before-id [who] of previous-leader
  record-sample
  set handover-count handover-count + 1
  start-recovery "single-promotion"
  ask previous-leader [ set is-leader? false set color (item role-id [red orange yellow green blue] - 2) set label "" set size 1.1 ]
  ask promoted [
    set role-id target-role
    set is-leader? true
    set color item role-id [red orange yellow green blue]
    set label (word "L" (role-id + 1))
    set size 2.2
  ]
  record-event "single-promotion" target-role before-id target-id (word "recovery=" recovery-status)
  record-sample
  ifelse auto-handover?
    [ set next-handover-tick (ticks + interval-ticks) ]
    [ set next-handover-tick -1 ]
end

to perform-handover [event-type]
  record-sample
  set handover-count handover-count + 1
  start-recovery event-type
  ; Choose all replacements before demoting any old leader; a role may have
  ; no followers after cross-role promotions, so use the global follower pool.
  let replacements shuffle sort turtles with [not is-leader?]
  if length replacements < 5 [ error "Handover requires at least five followers" ]
  foreach range 5 [ role ->
    let previous-leader first sort turtles with [is-leader? and role-id = role]
    let promoted item role replacements
    let before-id [who] of previous-leader
    let after-id [who] of promoted
    ask previous-leader [ set is-leader? false set color (item role-id [red orange yellow green blue] - 2) set label "" set size 1.1 ]
    ask promoted [ set role-id role set is-leader? true set color item role-id [red orange yellow green blue] set label (word "L" (role-id + 1)) set size 2.2 ]
    record-event (word event-type "-handover") role before-id after-id (word "recovery=" recovery-status)
  ]
  record-sample
end
@#$#@#$#@
GRAPHICS-WINDOW
250
10
820
520
-1
-1
4.6
1
10
1
1
1
0
0
0
1
-60
60
-38
38
1
1
1
ticks
30.0

BUTTON
10
10
82
38
SETUP
setup
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
87
10
159
38
GO
go
T
1
T
OBSERVER
NIL
NIL
NIL
NIL
0

BUTTON
164
10
235
38
STEP
go
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
10
42
82
69
BALANCED
apply-balanced
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
87
42
155
69
CLOSE
apply-close
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
160
42
235
69
LOOSE
apply-loose
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

BUTTON
10
74
235
101
MANUAL HANDOVER (5 LEADERS)
manual-handover
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

SLIDER
10
107
235
140
population
population
30
300
140
1
1
birds
HORIZONTAL

SLIDER
10
141
235
174
seed-value
seed-value
-100000
100000
2025
1
1
seed
HORIZONTAL

SLIDER
10
175
235
208
max-speed
max-speed
0.5
8
3.5
0.1
1
units/s
HORIZONTAL

SLIDER
10
209
235
242
max-acceleration
max-acceleration
0.1
10
4
0.1
1
units/s²
HORIZONTAL

SLIDER
10
243
235
276
separation-weight
separation-weight
0
5
1.8
0.1
1
weight
HORIZONTAL

SLIDER
10
277
235
310
alignment-weight
alignment-weight
0
5
1.0
0.1
1
weight
HORIZONTAL

SLIDER
10
311
235
344
cohesion-weight
cohesion-weight
0
5
0.8
0.1
1
weight
HORIZONTAL

SLIDER
10
345
235
378
leader-weight
leader-weight
0
5
1.4
0.1
1
weight
HORIZONTAL

SLIDER
10
379
235
412
perception-radius
perception-radius
1
20
9
0.5
1
units
HORIZONTAL

SLIDER
10
413
235
446
formation-radius
formation-radius
1
20
6
0.5
1
units
HORIZONTAL

SLIDER
10
447
235
480
noise-amplitude
noise-amplitude
0
1
0.08
0.01
1
units/s²
HORIZONTAL

CHOOSER
250
390
520
435
handover-interval-seconds
handover-interval-seconds
5 15 30
1

SLIDER
250
445
520
478
warmup-seconds
warmup-seconds
0
120
20
1
1
seconds
HORIZONTAL

SLIDER
535
390
820
423
promotion-bird-id
promotion-bird-id
0
300
5
1
1
bird ID
HORIZONTAL

SLIDER
535
440
820
473
promotion-role
promotion-role
0
4
0
1
1
role 0–4
HORIZONTAL

SWITCH
250
490
520
523
auto-handover?
auto-handover?
0
1
-1000

BUTTON
535
490
820
523
PROMOTE BIRD TO ROLE
promote-selected-bird
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

INPUTBOX
250
540
520
597
export-prefix
flocklab-run
1
0
String

BUTTON
250
605
520
638
EXPORT FULL CSV (NO OVERWRITE)
export-history
NIL
1
T
OBSERVER
NIL
NIL
NIL
NIL
1

MONITOR
840
10
1050
47
Global alignment (0–1)
global-alignment
2
1
11

MONITOR
1060
10
1280
47
Within-group alignment
within-group-alignment
2
1
11

MONITOR
840
51
1050
88
Follower → leader distance
assigned-leader-distance
2
1
11

MONITOR
1060
51
1280
88
Average speed
average-speed
2
1
11

MONITOR
840
92
1050
129
Leader count
leader-count
2
1
11

MONITOR
1060
92
1280
129
Handover count
handover-count
2
1
11

MONITOR
840
133
1050
170
Simulation time (s)
simulation-time
2
1
11

MONITOR
1060
133
1280
170
Latest recovery state
recovery-status
2
1
11

MONITOR
840
174
1280
211
Recovery time (s; -1 if n/a)
recovery-time
2
1
11

PLOT
840
218
1280
440
Heading alignment (global vs group)
Ticks
Alignment
0.0
100.0
0.0
1
true
true
"" ""
PENS
"global" 1.0 0 -2674135 true "" "plot global-alignment"
"within-group" 1.0 0 -10899396 true "" "plot within-group-alignment"

PLOT
840
450
1280
672
Mean assigned-leader distance
Ticks
Distance
0.0
100.0
0.0
100
true
false
"" ""
PENS
"distance" 1.0 0 -13345367 true "" "plot assigned-leader-distance"

@#$#@#$#@
## Flock Lab — Implementasi NetLogo TUBES 2

Model ini mengimplementasikan kawanan burung 2D yang terinspirasi video Birds-Swarm-Must-See.mp4. Ketentuan yang dikonfirmasi adalah **menggunakan NetLogo** dan **tepat lima pemimpin**. Pergantian pemimpin, metrik dan eksperimen interval merupakan fasilitas tambahan dari prototipe, bukan klaim bahwa semua fitur tersebut diwajibkan dosen.

### Cara menjalankan

1. Klik **SETUP** untuk memulai run baru dari seed dan parameter saat ini.
2. Klik **GO** sekali untuk berjalan terus; klik lagi untuk berhenti. Ini tombol toggle, bukan tombol yang harus ditahan.
3. **STEP** memajukan satu tick saat GO berhenti. Satu tick sama dengan 1/30 detik simulasi.
4. **MANUAL HANDOVER (5 LEADERS)** mengganti kelima pemimpin dengan lima pengikut berbeda dari seluruh kawanan. Semua pemimpin lama dikecualikan dari kandidat. Posisi dan velocity tidak diubah oleh handover.
5. Untuk mengganti satu peran, pilih **promotion-bird-id** dan **promotion-role**, lalu klik **PROMOTE BIRD TO ROLE**. Bird ID menggunakan `who` NetLogo (mulai 0); role 0–4 ditampilkan sebagai L1–L5. Perintah `promote-bird <id> <role>` dapat dipakai untuk ID di luar rentang slider setelah banyak resize.
6. **BALANCED / CLOSE / LOOSE** mengubah parameter interaksi tanpa mengubah seed. Klik SETUP sesudah memilih preset untuk perbandingan dari kondisi awal dengan seed sama.
7. Perubahan populasi 30–300 diterapkan pada `go` berikutnya; hanya pengikut yang dihapus saat populasi berkurang. Lima pemimpin tetap ada.
8. **auto-handover?** mengaktifkan jadwal otomatis. Pilihan interval 5, 15, 30 detik; handover pertama pada warmup + interval. Sesudah itu jadwal bertambah tepat sejumlah tick interval tanpa drift floating-point. Handover manual atau promosi tunggal menjadwalkan interval berikutnya dari waktu kejadian tersebut.
9. Mengubah mode otomatis, interval atau warmup mencatat event dan memulai ulang jadwal pada waktu saat ini + warmup + interval. Perubahan alignment atau parameter flocking lainnya tidak menunda jadwal.
10. Slider kecepatan bawaan NetLogo hanya mengatur kecepatan pemutaran, bukan timestep model.

### Aturan dan asumsi

- Agen berada pada bidang berbatas x = -60..60 dan y = -38..38. Wrapping dimatikan: burung di sisi berlawanan bukan tetangga melalui tepi dunia.
- Lima pemimpin dibedakan melalui warna, ukuran lebih besar dan label L1–L5. Setiap pengikut mempunyai role penugasan. Penugasan tidak berubah kecuali burung dipromosikan; pemimpin lama menjadi pengikut dari role lamanya.
- **Separation** mendorong burung menjauh dari tetangga menggunakan arah berlawanan terhadap delta posisi, dibobot terbalik dengan kuadrat jarak dan diskalakan dengan $1/\sqrt{m_i}$ agar gaya tolak tetap responsif pada kepadatan tinggi. **Alignment** mengarah ke rerata velocity tetangga. **Cohesion** mengarah ke rerata posisi tetangga. Tetangga diukur dalam perception-radius; tidak ada jaminan bebas tabrakan.
- Pengikut tertarik ke offset stabil di sekitar pemimpin role-nya. Gaya tarik pemimpin disaturasi secara halus hingga magnitudo maksimum 3,0 di luar `formation-radius` agar separation, alignment, dan cohesion tetap bekerja saat pengikut mengejar dari jarak jauh. Follower mempunyai pengetahuan global mengenai assigned leader, meskipun pemimpin di luar radius persepsi lokal.
- Pemimpin diarahkan ke slot di sekitar pusat virtual bergerak secara koheren (orbit terpadu) agar kelima sub-kelompok tetap membentuk satu kawanan besar yang mengalir. Lintasan ini asumsi implementasi untuk mengarahkan kawanan, bukan mekanisme biologis yang dapat dibuktikan dari video.
- Update memakai dua fase: semua next-velocity dihitung dari state lama, lalu velocity dan posisi seluruh burung diterapkan. Integrasi Euler semi-implisit, timestep 1/30 detik, batas speed/acceleration, soft boundary dan clamp koordinat.
- Kondisi awal pengikut tersebar acak lalu berkumpul mengikuti role. Noise merupakan gaya acak uniform yang dikendalikan seed; bukan turbulensi fisik atau inferensi dari rekaman.
- `seed-value` baru efektif saat SETUP. `run-seed` mempertahankan seed asli run saat kontrol seed diubah di tengah jalan. Membaca metrik tidak mengonsumsi RNG simulasi atau mengubah trajectory.
- Model mengabaikan ketinggian, perspektif kamera, energi, aerodinamika, cuaca, predator dan variasi biologis. Ini model pendidikan, bukan reproduksi frame demi frame atau prediksi ilmiah yang telah dikalibrasi.

### Metrik dan recovery

- **global-alignment** = panjang jumlah vektor velocity / jumlah speed seluruh burung, pada rentang 0–1. Dua subkelompok teratur yang bergerak berlainan arah dapat memiliki alignment global lebih rendah.
- **within-group-alignment** = rata-rata alignment berbobot speed di dalam masing-masing dari lima sub-kelompok role (0–4), untuk membedakan kekompakan internal sub-kelompok dari keselarasan global.
- **assigned-leader-distance** = rerata jarak pengikut ke pemimpin role-nya; pemimpin tidak termasuk pembagi.
- Monitor juga menampilkan average-speed, simulation-time, leader-count dan handover-count.
- Recovery adalah definisi operasional tambahan. Baseline dihitung dari sampel pada 3 detik **sebelum** switch, tidak termasuk tick switch. Alignment harus >= baseline alignment − 0.05 dan jarak <= baseline jarak × 1.10 terus selama dua detik penuh. Pemeriksaan dilakukan setiap tick.
- **recovery-time** adalah waktu sejak handover sampai jendela stabil dua detik selesai, termasuk waktu gangguan sebelumnya; bukan selalu dua detik.
- Status `insufficient-baseline`: data pre-switch belum cukup tiga detik. `pending`: pemulihan belum lengkap. `censored`: ada switch berikutnya sebelum pulih. `recovered`: syarat stabil terpenuhi. Pending saat run berakhir adalah right-censored, bukan recovery nol. Reporter mengembalikan -1 jika belum recovered.

### Riwayat dan ekspor

Riwayat disimpan lengkap, newest-first, bukan ring buffer. Sampling setiap enam tick/0.2 detik ditambah kejadian; baris pada tick yang sama diperbarui menjadi state terakhir. Event log tetap menyimpan setiap handover.

Set `export-prefix` ke nama file lokal tanpa ekstensi; direktori parent harus sudah ada. Klik **EXPORT FULL CSV (NO OVERWRITE)** untuk menghasilkan:

- `_timeseries.csv`: 23 kolom; tick, waktu simulasi, metrik global, run seed, handover count, lima leader IDs berurutan role, seluruh parameter saat sampel, dan `within_group_alignment`. Header adalah skema kanonis.
- `_events.csv`: tick, waktu, tipe event, role, before/after leader ID dan detail perubahan parameter. Satu switch-all menghasilkan lima baris role pada tick sama.
- `_recovery.csv`: switch ID, start tick, tipe, baseline, status, stable-start tick dan elapsed recovery.
- `_metadata.csv`: seed asli, requested seed control, parameter terakhir, timestep, waktu akhir dan interpretasi recovery.

Salah satu target sudah ada => ekspor ditolak, tidak menimpa data. Semua keluaran adalah data sintetis dari model. Setup menghapus riwayat run sebelumnya, jadi ekspor dahulu jika perlu menyimpannya.

Skema list internal:

- `time-series-history`: lima kolom metrik awal seperti header CSV, lalu `run_seed`, `handover_count`, `leader_ids`, kemudian `parameter-signature`.
- `parameter-signature`: population, seed-value, max-speed, max-acceleration, separation-weight, alignment-weight, cohesion-weight, leader-weight, perception-radius, formation-radius, noise-amplitude, auto-handover?, handover-interval-seconds, warmup-seconds.
- `events-history`: `[tick time_s event_type role_id before_leader_id after_leader_id details]`.
- `recovery-history`: `[switch_id start_tick event_type baseline_alignment baseline_distance status stable_start_tick recovery_time_s]`.

### Eksperimen matched-seed

Dari folder TUBES2:

```bash
python3 experiments/run_experiments.py --seeds 101,202,303 --duration-seconds 60 --population 30 --output runs/study-01
```

Setiap seed dipakai kembali pada kondisi interval 5/15/30, dengan parameter lain tetap dan warmup 20 detik. Runner menghasilkan ringkasan dan empat CSV per kondisi. Durasi 60 detik / populasi 30 adalah pilot teknis, bukan studi statistik final. Untuk kesimpulan ilmiah, tentukan durasi, seed, transient exclusion dan analisis censored recovery sebelum menjalankan studi.

### Referensi dan batas verifikasi

Konsep separation/alignment/cohesion mengikuti keluarga model Boids (Craig Reynolds, 1987). Model lima role ini implementasi tersendiri, bukan salinan kode model Flocking NetLogo; lihat https://ccl.northwestern.edu/netlogo/models/Flocking untuk referensi pembanding. Video tugas tetap berada di folder parent dan tidak dibundel/distribusikan ulang.

Model dan harness diuji menggunakan NetLogo 6.4.0 dengan extension csv bawaan. Versi NetLogo lain belum diuji. Implementasi tetap lokal: tidak membutuhkan hosting, akun, API key atau layanan jaringan.

@#$#@#$#@
default
true
0
Polygon -7500403 true true 150 5 40 250 150 205 260 250

@#$#@#$#@
NetLogo 6.4.0
@#$#@#$#@
setup
@#$#@#$#@
@#$#@#$#@
@#$#@#$#@
@#$#@#$#@
default
0.0
-0.2 0 0.0 1.0
0.0 1 1.0 0.0
0.2 0 0.0 1.0
link direction
true
0
Line -7500403 true 150 150 90 180
Line -7500403 true 150 150 210 180
@#$#@#$#@
0
@#$#@#$#@
