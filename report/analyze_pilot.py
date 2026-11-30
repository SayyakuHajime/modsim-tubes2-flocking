#!/usr/bin/env python3
"""Recompute report tables and curves from real NetLogo experiment CSVs only."""
from pathlib import Path
import csv
import hashlib
import json
import math
import shutil
import statistics

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MAIN_STUDY = ROOT / 'runs/main-study-140'
PRESET_DIRS = {
    'Close': ROOT / 'runs/preset-close-140',
    'Balanced': MAIN_STUDY,
    'Loose': ROOT / 'runs/preset-loose-140',
}
SEEDS = [101, 202, 303]
INTERVALS = [5, 15, 30]
DURATION_S = 180
WARMUP_S = 20
EXPECTED_ROWS = DURATION_S * 5 + 1  # 0.2 s sampling -> 901 rows
EXPECTED_COLS = 23


def time_average(times, values):
    if len(times) != len(values) or len(times) < 2:
        raise ValueError('At least two matching observations are required')
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Times must strictly increase')
    area = sum((b - a) * (u + v) / 2 for a, b, u, v in zip(times, times[1:], values, values[1:]))
    return area / (times[-1] - times[0])


def read_csv(path):
    with path.open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


def fmt(value, digits=3):
    return f'{value:.{digits}f}'.replace('.', ',')


def analyze_run(run_dir, seed, interval, source_hashes):
    prefix = run_dir / f'interval-{interval}-seed-{seed}'
    paths = {
        kind: Path(str(prefix) + '_' + kind + '.csv')
        for kind in ['timeseries', 'events', 'recovery', 'metadata']
    }
    for path in paths.values():
        source_hashes[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    rows = read_csv(paths['timeseries'])
    events = read_csv(paths['events'])
    recovery = read_csv(paths['recovery'])
    assert len(rows) == EXPECTED_ROWS and len(rows[0]) == EXPECTED_COLS, (
        f'{prefix}: expected {EXPECTED_ROWS}x{EXPECTED_COLS}, got {len(rows)}x{len(rows[0])}'
    )
    times = [float(row['sim_time_s']) for row in rows]
    assert times[0] == 0 and times[-1] == DURATION_S
    metric_keys = [
        'global_alignment',
        'within_group_alignment',
        'mean_assigned_leader_distance',
        'average_speed',
    ]
    assert all(math.isfinite(float(row[k])) for row in rows for k in metric_keys)
    assert all(0 <= float(row['global_alignment']) <= 1 + 1e-9 for row in rows)
    assert all(0 <= float(row['within_group_alignment']) <= 1 + 1e-9 for row in rows)

    autos = [row for row in events if row['event_type'] == 'auto-handover']
    event_ticks = sorted(set(int(row['tick']) for row in autos))
    expected_ticks = list(range((WARMUP_S + interval) * 30, DURATION_S * 30 + 1, interval * 30))
    assert event_ticks == expected_ticks, f'{prefix}: event tick mismatch'
    assert len(autos) == 5 * len(event_ticks)

    selected = [row for row in rows if WARMUP_S <= float(row['sim_time_s']) <= DURATION_S]
    post_times = [float(row['sim_time_s']) for row in selected]
    alignment = time_average(post_times, [float(row['global_alignment']) for row in selected])
    within_group = time_average(post_times, [float(row['within_group_alignment']) for row in selected])
    distance = time_average(post_times, [float(row['mean_assigned_leader_distance']) for row in selected])
    speed = time_average(post_times, [float(row['average_speed']) for row in selected])

    counts = {
        status: sum(row['status'] == status for row in recovery)
        for status in ['recovered', 'censored', 'pending', 'insufficient-baseline']
    }
    observed = [float(row['recovery_time_s']) for row in recovery if row['status'] == 'recovered']
    assert sum(counts.values()) == len(event_ticks)

    pre_treatment = [
        (
            row['global_alignment'],
            row['within_group_alignment'],
            row['mean_assigned_leader_distance'],
            row['average_speed'],
            row['leader_ids'],
        )
        for row in rows
        if float(row['sim_time_s']) <= WARMUP_S
    ]
    record = dict(
        seed=seed,
        interval=interval,
        alignment=alignment,
        within_group=within_group,
        distance=distance,
        speed=speed,
        handovers=len(event_ticks),
        **counts,
        observed_recovery_times=observed,
        observed_recovery_mean=statistics.mean(observed) if observed else None,
    )
    return record, rows, pre_treatment


def main():
    generated = HERE / 'generated'
    figures = HERE / 'figures'
    generated.mkdir(exist_ok=True)
    figures.mkdir(exist_ok=True)

    runs = []
    series = {}
    source_hashes = {}
    for seed in SEEDS:
        early_reference = None
        for interval in INTERVALS:
            rec, rows, pre = analyze_run(MAIN_STUDY, seed, interval, source_hashes)
            if early_reference is None:
                early_reference = pre
            else:
                assert pre == early_reference, f'Matched pre-treatment trajectories differ for seed {seed}'
            runs.append(rec)
            series[seed, interval] = rows

    groups = []
    for interval in INTERVALS:
        matching = [run for run in runs if run['interval'] == interval]
        observed = [value for run in matching for value in run['observed_recovery_times']]
        groups.append(dict(
            interval=interval,
            alignment_mean=statistics.mean(run['alignment'] for run in matching),
            alignment_sd=statistics.stdev(run['alignment'] for run in matching),
            within_group_mean=statistics.mean(run['within_group'] for run in matching),
            within_group_sd=statistics.stdev(run['within_group'] for run in matching),
            distance_mean=statistics.mean(run['distance'] for run in matching),
            distance_sd=statistics.stdev(run['distance'] for run in matching),
            speed_mean=statistics.mean(run['speed'] for run in matching),
            speed_sd=statistics.stdev(run['speed'] for run in matching),
            handovers=sum(run['handovers'] for run in matching),
            recovered=sum(run['recovered'] for run in matching),
            censored=sum(run['censored'] for run in matching),
            pending=sum(run['pending'] for run in matching),
            observed_recovery_mean=statistics.mean(observed) if observed else None,
        ))

    preset_summary = []
    preset_series = {}
    for preset_name, pdir in PRESET_DIRS.items():
        p_runs = []
        for seed in SEEDS:
            rec, rows, _ = analyze_run(pdir, seed, 15, source_hashes)
            p_runs.append(rec)
            preset_series[preset_name, seed] = rows
        observed = [value for r in p_runs for value in r['observed_recovery_times']]
        preset_summary.append(dict(
            preset=preset_name,
            alignment_mean=statistics.mean(r['alignment'] for r in p_runs),
            alignment_sd=statistics.stdev(r['alignment'] for r in p_runs),
            within_group_mean=statistics.mean(r['within_group'] for r in p_runs),
            within_group_sd=statistics.stdev(r['within_group'] for r in p_runs),
            distance_mean=statistics.mean(r['distance'] for r in p_runs),
            distance_sd=statistics.stdev(r['distance'] for r in p_runs),
            speed_mean=statistics.mean(r['speed'] for r in p_runs),
            speed_sd=statistics.stdev(r['speed'] for r in p_runs),
            handovers=sum(r['handovers'] for r in p_runs),
            recovered=sum(r['recovered'] for r in p_runs),
            censored=sum(r['censored'] for r in p_runs),
            pending=sum(r['pending'] for r in p_runs),
            observed_recovery_mean=statistics.mean(observed) if observed else None,
        ))

    result = dict(
        window_seconds=[WARMUP_S, DURATION_S],
        run_duration_seconds=DURATION_S,
        population=140,
        seeds=SEEDS,
        intervals=INTERVALS,
        integration='trapezoidal over sampled metrics',
        runs=runs,
        groups=groups,
        presets=preset_summary,
        source_sha256=source_hashes,
    )
    (generated / 'analysis.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')

    with (generated / 'run-metrics.csv').open('w', newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow([
            'seed', 'interval_s', 'time_mean_alignment', 'time_mean_within_group',
            'time_mean_distance', 'time_mean_speed', 'recovered', 'censored', 'pending',
            'observed_recovery_mean_s',
        ])
        for run in runs:
            writer.writerow([
                run['seed'], run['interval'], run['alignment'], run['within_group'],
                run['distance'], run['speed'], run['recovered'], run['censored'],
                run['pending'], run['observed_recovery_mean'],
            ])

    detailed = []
    for run in runs:
        observed = fmt(run['observed_recovery_mean'], 2) if run['observed_recovery_mean'] is not None else 'n/a'
        detailed.append(
            f"{run['seed']} & {run['interval']} & {fmt(run['alignment'])} & {fmt(run['within_group'])} "
            f"& {fmt(run['distance'], 2)} & {run['recovered']}/{run['handovers']} & {observed} \\"
        )
    (generated / 'run-table.tex').write_text('\n'.join(detailed) + '\n', encoding='utf-8')

    grouped = []
    recovery_table = []
    for group in groups:
        grouped.append(
            f"{group['interval']} & {fmt(group['alignment_mean'])} $\\pm$ {fmt(group['alignment_sd'])} "
            f"& {fmt(group['within_group_mean'])} $\\pm$ {fmt(group['within_group_sd'])} "
            f"& {fmt(group['distance_mean'], 2)} $\\pm$ {fmt(group['distance_sd'], 2)} "
            f"& {fmt(group['speed_mean'], 2)} $\\pm$ {fmt(group['speed_sd'], 2)} \\"
        )
        observed = fmt(group['observed_recovery_mean'], 2) if group['observed_recovery_mean'] is not None else 'n/a'
        recovery_table.append(
            f"{group['interval']} & {group['handovers']} & {group['recovered']} "
            f"& {group['censored']} & {group['pending']} & {observed} \\"
        )
    (generated / 'group-table.tex').write_text('\n'.join(grouped) + '\n', encoding='utf-8')
    (generated / 'recovery-table.tex').write_text('\n'.join(recovery_table) + '\n', encoding='utf-8')

    preset_rows = []
    for item in preset_summary:
        observed = fmt(item['observed_recovery_mean'], 2) if item['observed_recovery_mean'] is not None else 'n/a'
        preset_rows.append(
            f"{item['preset']} & {fmt(item['alignment_mean'])} $\\pm$ {fmt(item['alignment_sd'])} "
            f"& {fmt(item['within_group_mean'])} $\\pm$ {fmt(item['within_group_sd'])} "
            f"& {fmt(item['distance_mean'], 2)} $\\pm$ {fmt(item['distance_sd'], 2)} "
            f"& {fmt(item['speed_mean'], 2)} $\\pm$ {fmt(item['speed_sd'], 2)} "
            f"& {item['recovered']}/{item['handovers']} & {observed} \\"
        )
    (generated / 'preset-table.tex').write_text('\n'.join(preset_rows) + '\n', encoding='utf-8')

    # Downsample curves to 1.0 s (every 5th row from 0.2 s) so pgfplots stays crisp and fast
    with (figures / 'pilot-curves.csv').open('w', newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(['time'] + [f'{k}{interval}' for interval in INTERVALS for k in ['a', 'w', 'd']])
        for i in range(0, EXPECTED_ROWS, 5):
            values = [float(series[SEEDS[0], INTERVALS[0]][i]['sim_time_s'])]
            for interval in INTERVALS:
                for key in ['global_alignment', 'within_group_alignment', 'mean_assigned_leader_distance']:
                    values.append(statistics.mean(float(series[seed, interval][i][key]) for seed in SEEDS))
            writer.writerow(values)

    with (figures / 'preset-curves.csv').open('w', newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(['time'] + [f'{k}{p.lower()}' for p in PRESET_DIRS for k in ['a', 'w', 'd']])
        for i in range(0, EXPECTED_ROWS, 5):
            values = [float(preset_series['Balanced', SEEDS[0]][i]['sim_time_s'])]
            for pname in PRESET_DIRS:
                for key in ['global_alignment', 'within_group_alignment', 'mean_assigned_leader_distance']:
                    values.append(statistics.mean(float(preset_series[pname, seed][i][key]) for seed in SEEDS))
            writer.writerow(values)

    source_image = ROOT / 'evidence/final-gui-layout/world-run.png'
    if source_image.exists():
        shutil.copy2(source_image, figures / 'swarm.png')

    print(json.dumps({
        'runs': len(runs),
        'groups': groups,
        'presets': preset_summary,
        'matched_pre_treatment': 'PASS',
        'inputs': len(source_hashes),
    }, indent=2))


if __name__ == '__main__':
    main()
