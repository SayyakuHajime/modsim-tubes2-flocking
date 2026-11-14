#!/usr/bin/env python3
"""Recompute report tables/curves from the existing, real pilot CSVs only."""
from pathlib import Path
import csv
import hashlib
import json
import math
import shutil
import statistics

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PILOT = ROOT / 'runs/verified-pilot'
SEEDS = [101, 202, 303]
INTERVALS = [5, 15, 30]

def time_average(times, values):
    if len(times) != len(values) or len(times) < 2:
        raise ValueError('At least two matching observations are required')
    if any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError('Times must strictly increase')
    area = sum((b-a) * (u+v) / 2 for a,b,u,v in zip(times,times[1:],values,values[1:]))
    return area / (times[-1] - times[0])

def read_csv(path):
    with path.open(newline='', encoding='utf-8') as handle:
        return list(csv.DictReader(handle))

def fmt(value, digits=3):
    return f'{value:.{digits}f}'.replace('.', ',')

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
            prefix = PILOT / f'interval-{interval}-seed-{seed}'
            paths = {kind: Path(str(prefix) + '_' + kind + '.csv') for kind in ['timeseries','events','recovery','metadata']}
            for path in paths.values():
                source_hashes[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
            rows = read_csv(paths['timeseries'])
            events = read_csv(paths['events'])
            recovery = read_csv(paths['recovery'])
            assert len(rows) == 301 and len(rows[0]) == 22
            times = [float(row['sim_time_s']) for row in rows]
            assert times[0] == 0 and times[-1] == 60
            assert all(math.isfinite(float(row[key])) for row in rows for key in ['global_alignment','mean_assigned_leader_distance','average_speed'])
            assert all(0 <= float(row['global_alignment']) <= 1 + 1e-9 for row in rows)
            before = [(row['global_alignment'], row['mean_assigned_leader_distance'],row['average_speed'],row['leader_ids']) for row in rows if float(row['sim_time_s']) <= 20]
            if early_reference is None:
                early_reference = before
            else:
                assert before == early_reference, 'Matched pre-treatment trajectories differ'
            autos = [row for row in events if row['event_type'] == 'auto-handover']
            event_ticks = sorted(set(int(row['tick']) for row in autos))
            assert event_ticks == list(range((20+interval)*30, 1801, interval*30))
            assert len(autos) == 5 * len(event_ticks)
            selected = [row for row in rows if 20 <= float(row['sim_time_s']) <= 60]
            post_times = [float(row['sim_time_s']) for row in selected]
            alignment = time_average(post_times,[float(row['global_alignment']) for row in selected])
            distance = time_average(post_times,[float(row['mean_assigned_leader_distance']) for row in selected])
            counts = {status: sum(row['status'] == status for row in recovery) for status in ['recovered','censored','pending','insufficient-baseline']}
            observed = [float(row['recovery_time_s']) for row in recovery if row['status'] == 'recovered']
            assert sum(counts.values()) == len(event_ticks)
            runs.append(dict(seed=seed, interval=interval, alignment=alignment, distance=distance,
                             handovers=len(event_ticks), **counts, observed_recovery_times=observed,
                             observed_recovery_mean=statistics.mean(observed) if observed else None))
            series[seed,interval] = rows
    groups = []
    for interval in INTERVALS:
        matching = [run for run in runs if run['interval'] == interval]
        observed = [value for run in matching for value in run['observed_recovery_times']]
        groups.append(dict(interval=interval,
                           alignment_mean=statistics.mean(run['alignment'] for run in matching),
                           alignment_sd=statistics.stdev(run['alignment'] for run in matching),
                           distance_mean=statistics.mean(run['distance'] for run in matching),
                           distance_sd=statistics.stdev(run['distance'] for run in matching),
                           handovers=sum(run['handovers'] for run in matching),
                           recovered=sum(run['recovered'] for run in matching),
                           censored=sum(run['censored'] for run in matching),
                           pending=sum(run['pending'] for run in matching),
                           observed_recovery_mean=statistics.mean(observed) if observed else None))
    result = dict(window_seconds=[20,60], run_duration_seconds=60, population=30, seeds=SEEDS,
                  intervals=INTERVALS, integration='trapezoidal over sampled metrics', runs=runs, groups=groups,
                  source_sha256=source_hashes)
    (generated/'analysis.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    with (generated/'run-metrics.csv').open('w',newline='') as handle:
        writer=csv.writer(handle, lineterminator='\n')
        writer.writerow(['seed','interval_s','time_mean_alignment','time_mean_distance','recovered','censored','pending','observed_recovery_mean_s'])
        for run in runs:
            writer.writerow([run['seed'],run['interval'],run['alignment'],run['distance'],run['recovered'],run['censored'],run['pending'],run['observed_recovery_mean']])
    detailed = []
    for run in runs:
        observed = fmt(run['observed_recovery_mean'],2) if run['observed_recovery_mean'] is not None else 'n/a'
        detailed.append(f"{run['seed']} & {run['interval']} & {fmt(run['alignment'])} & {fmt(run['distance'])} & {run['recovered']}/{run['handovers']} & {observed} \\\\")
    (generated/'run-table.tex').write_text('\n'.join(detailed)+'\n')
    grouped = []
    recovery_table = []
    for group in groups:
        grouped.append(f"{group['interval']} & {fmt(group['alignment_mean'])} $\\pm$ {fmt(group['alignment_sd'])} & {fmt(group['distance_mean'])} $\\pm$ {fmt(group['distance_sd'])} \\\\")
        observed = fmt(group['observed_recovery_mean'],2) if group['observed_recovery_mean'] is not None else 'n/a'
        recovery_table.append(f"{group['interval']} & {group['handovers']} & {group['recovered']} & {group['censored']} & {group['pending']} & {observed} \\\\")
    (generated/'group-table.tex').write_text('\n'.join(grouped)+'\n')
    (generated/'recovery-table.tex').write_text('\n'.join(recovery_table)+'\n')
    with (figures/'pilot-curves.csv').open('w',newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(['time']+[f'{key}{interval}' for interval in INTERVALS for key in ['a','d']])
        for i in range(301):
            values=[float(series[SEEDS[0],INTERVALS[0]][i]['sim_time_s'])]
            for interval in INTERVALS:
                for key in ['global_alignment','mean_assigned_leader_distance']:
                    values.append(statistics.mean(float(series[seed,interval][i][key]) for seed in SEEDS))
            writer.writerow(values)
    source_image = ROOT/'evidence/final-gui-layout/world-run.png'
    shutil.copy2(source_image,figures/'swarm.png')
    print(json.dumps({'runs':len(runs),'groups':groups,'matched_pre_treatment':'PASS','inputs':len(source_hashes)},indent=2))

if __name__ == '__main__':
    main()
