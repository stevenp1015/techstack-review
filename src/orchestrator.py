"""
Master Orchestrator — Runs the full content pipeline cycle.
Can be triggered manually or by cron.

Full Cycle:
1. Research → 2. Generate Content → 3. Build Site → 4. Deploy
"""

import sys
import subprocess
import json
from pathlib import Path
from datetime import datetime, timezone

SRC_DIR = Path(__file__).resolve().parent
PIPELINE_DIR = SRC_DIR.parent
DATA_DIR = PIPELINE_DIR / "data"
LOG_FILE = PIPELINE_DIR / "logs" / "orchestrator.log"
METRICS_FILE = PIPELINE_DIR / "data" / "metrics.json"

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
METRICS_FILE.parent.mkdir(parents=True, exist_ok=True)


def log(msg: str):
    """Log with timestamp."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a") as f:
        f.write(line + "\n")


def run_step(name: str, script: str) -> bool:
    """Run a pipeline step and log result."""
    log(f"Starting: {name}")
    result = subprocess.run(
        [sys.executable, script],
        capture_output=True, text=True, timeout=300,
        env={"TAVILY_API_KEY": subprocess.check_output(
            "grep TAVILY_API_KEY ~/.hermes/.env | head -1 | cut -d= -f2",
            shell=True, text=True
        ).strip()}
    )

    if result.returncode == 0:
        log(f"OK: {name}")
        for line in result.stdout.strip().split("\n")[-3:]:
            if line:
                log(f"  {line.strip()}")
        return True
    else:
        log(f"FAIL: {name}")
        log(f"  stdout: {result.stdout[-300:]}")
        log(f"  stderr: {result.stderr[-300:]}")
        return False


def update_metrics(success: bool, cycle_time: float):
    """Update pipeline metrics."""
    metrics = {"cycles": 0, "successes": 0, "failures": 0, "last_run": None, "avg_time": 0}
    if METRICS_FILE.exists():
        with open(METRICS_FILE) as f:
            try:
                metrics = json.load(f)
            except json.JSONDecodeError:
                pass

    metrics["cycles"] += 1
    if success:
        metrics["successes"] += 1
    else:
        metrics["failures"] += 1
    metrics["last_run"] = datetime.now(timezone.utc).isoformat()
    metrics["last_cycle_time"] = round(cycle_time, 2)
    metrics["avg_time"] = round(
        ((metrics.get("avg_time", 0) * (metrics["cycles"] - 1)) + cycle_time) / metrics["cycles"], 2
    )

    with open(METRICS_FILE, "w") as f:
        json.dump(metrics, f, indent=2)


def full_cycle() -> bool:
    """Execute a full pipeline cycle."""
    import time
    start = time.time()

    log("=" * 60)
    log("CONTENT PIPELINE CYCLE STARTED")
    log("=" * 60)

    # Step 1: Research
    research_ok = run_step("Research", str(SRC_DIR / "research_engine.py"))
    if not research_ok:
        log("Research failed — aborting cycle")
        update_metrics(False, time.time() - start)
        return False

    # Step 2: Generate Content
    content_ok = run_step("Content Generation", str(SRC_DIR / "content_generator.py"))
    if not content_ok:
        log("Content generation failed — aborting cycle")
        update_metrics(False, time.time() - start)
        return False

    # Step 3: Build Site
    build_ok = run_step("Site Build", str(SRC_DIR / "site_builder.py"))
    if not build_ok:
        log("Site build failed — aborting cycle")
        update_metrics(False, time.time() - start)
        return False

    # Step 4: Deploy (currently local-only, deploy when repo exists)
    # deploy_ok = run_step("Deploy", str(SRC_DIR / "deployer.py"))

    elapsed = time.time() - start
    log(f"CYCLE COMPLETE in {elapsed:.1f}s")
    update_metrics(True, elapsed)
    return True


if __name__ == "__main__":
    success = full_cycle()
    sys.exit(0 if success else 1)
