import os
import time
import random
import statistics
import threading
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
from cassandra.cluster import Cluster, ExecutionProfile, EXEC_PROFILE_DEFAULT
from cassandra.auth import PlainTextAuthProvider
from cassandra import ConsistencyLevel

NUM_INSERTS    = 5000           # writes per consistency-level run
CONCURRENCY    = 256             # max in-flight requests
NUM_RUNS       = 3               # timed runs per level
WARMUP_INSERTS = 500             # warm-up writes (discarded)

SENSOR_IDS   = [f"BENCH_{i:03d}" for i in range(20)]
METRIC_TYPES = ["voltage", "current", "power_factor", "temp"]
UNITS        = {"voltage": "V", "current": "A", "power_factor": "", "temp": "C"}

# Load .env from project root
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
load_dotenv(env_path)

def get_session(cl):
    """Return (cluster, session) for a given ConsistencyLevel."""
    profile = ExecutionProfile(consistency_level=cl)
    auth = PlainTextAuthProvider("cassandra", os.getenv("CASSANDRA_PASSWORD"))
    cluster = Cluster(
        [os.getenv("CASSANDRA_HOST", "localhost")],
        port=9042,
        auth_provider=auth,
        execution_profiles={EXEC_PROFILE_DEFAULT: profile}
    )
    return cluster, cluster.connect("gridsense")

def generate_rows(n, base_time=None):
    if base_time is None:
        base_time = datetime.now(timezone.utc)
    rows = []
    for _ in range(n):
        sid    = random.choice(SENSOR_IDS)
        metric = random.choice(METRIC_TYPES)
        ts     = base_time - timedelta(seconds=random.uniform(0, 3600))
        value  = {
            "voltage":      round(random.gauss(230, 5), 3),
            "current":      round(random.gauss(15, 3), 3),
            "power_factor": round(random.uniform(0.85, 1.0), 4),
            "temp":         round(random.gauss(45, 10), 2),
        }[metric]
        quality = random.choices([0, 1, 2], weights=[95, 4, 1])[0]
        rows.append((sid, ts, metric, value, UNITS[metric], quality))
    return rows

def timed_sequential_writes(session, prepared, rows):
    """
    Execute writes one by one (synchronously).
    Returns (latencies_ms_list, failed_count, total_wall_clock).
    """
    latencies_ms = []
    failed = 0

    t_batch_start = time.monotonic()

    for row in rows:
        t_req_start = time.monotonic()
        try:
            session.execute(prepared, row)
            elapsed_ms = (time.monotonic() - t_req_start) * 1000
            latencies_ms.append(elapsed_ms)
        except Exception:
            failed += 1

    t_batch_end = time.monotonic()
    wall_clock = t_batch_end - t_batch_start
    return latencies_ms, failed, wall_clock

def bench_one_level(level_name, cl):
    print(f"\n--- {level_name} ---")
    cluster, session = get_session(cl)
    prepared = session.prepare("""
        INSERT INTO sensor_readings
            (sensor_id, reading_time, metric_type, value, unit, quality_flag)
        VALUES (?, ?, ?, ?, ?, ?)
    """)

    # Warm‑up (not timed)
    timed_sequential_writes(session, prepared,
                            generate_rows(WARMUP_INSERTS))
    print(f"Warm‑up done ({WARMUP_INSERTS} writes)")

    all_throughputs = []
    all_latencies   = []          # real per-request latencies
    total_failed    = 0

    for run in range(1, NUM_RUNS + 1):
        rows = generate_rows(NUM_INSERTS)
        latencies, failed, duration = timed_sequential_writes(
            session, prepared, rows
        )

        ok = len(latencies)                # number of successful writes
        throughput = ok / duration
        all_throughputs.append(throughput)
        all_latencies.extend(latencies)
        total_failed += failed

        avg_lat = statistics.mean(latencies) if latencies else 0
        print(f"Run {run}: {duration:.2f}s, {throughput:,.0f} writes/s, "
              f"avg {avg_lat:.2f} ms, failed {failed}")

    # Percentiles from the collected real latencies
    sorted_lat = sorted(all_latencies)
    n = len(sorted_lat)
    def pctl(p):
        if n == 0: return float("nan")
        idx = max(0, int(n * p / 100) - 1)
        return sorted_lat[idx]

    cluster.shutdown()
    return {
        "level":    level_name,
        "mean_tp":  statistics.mean(all_throughputs),
        "stdev_tp": statistics.stdev(all_throughputs) if len(all_throughputs) > 1 else 0,
        "p50_ms":   pctl(50),
        "p95_ms":   pctl(95),
        "failed":   total_failed,
    }

if __name__ == "__main__":
    print("Cassandra Write Throughput vs Consistency Level\n"
          f"Inserts per run: {NUM_INSERTS:,}, concurrency: {CONCURRENCY}, runs: {NUM_RUNS}\n"
          "Single‑node cluster, RF=1")

    results = []
    for name, cl in [("ONE", ConsistencyLevel.ONE),
                     ("LOCAL_QUORUM", ConsistencyLevel.LOCAL_QUORUM),
                     ("ALL", ConsistencyLevel.ALL)]:
        results.append(bench_one_level(name, cl))

    # Final comparison table
    print(f"\n{'─'*70}")
    print(f"  {'Level':<14} {'Throughput (writes/s)':>22} {'p50 (ms)':>10} {'p95 (ms)':>10} {'Failed':>8}")
    print(f"{'─'*70}")
    for r in results:
        print(f"  {r['level']:<14} {r['mean_tp']:>13,.0f} ± {r['stdev_tp']:>6,.0f}   "
              f"{r['p50_ms']:>10.2f} {r['p95_ms']:>10.2f} {r['failed']:>8}")
    print(f"{'─'*70}")