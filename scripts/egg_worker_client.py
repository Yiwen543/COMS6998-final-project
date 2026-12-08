"""Persistent per-workload Rust worker client (fresh E-Graph per request).

Includes worker spawn, readiness handshake, IPC/JSON roundtrip, Rust internal
micro-timings (parse / saturate / explain), and clean shutdown inside explicit
counters so no first-use or teardown cost is hidden.
"""
from collections import Counter
import json
from pathlib import Path
import subprocess
import time


class PersistentEggWorker:
    """Manages one fresh egg_persistent_worker process for a single workload run."""

    def __init__(self, binary):
        self.binary = Path(binary).resolve(strict=True)
        self.proc = None
        self.timing = Counter()
        self.calls = 0

    def start(self):
        if self.proc is not None:
            return
        t0 = time.perf_counter()
        self.proc = subprocess.Popen(
            [str(self.binary)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )
        self.proc.stdin.write('{"cmd":"ping"}\n')
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"persistent worker failed on ping: {err.strip()}")
        resp = json.loads(line)
        if not resp.get("ok") or resp.get("worker") != "fresh-egraph-per-request":
            raise RuntimeError(f"unexpected worker ping response: {resp}")
        self.timing["worker_spawn_s"] += time.perf_counter() - t0

    def request(self, cmd, payload):
        if cmd not in ("prove", "plan"):
            raise ValueError(f"unsupported worker cmd {cmd!r}")
        if self.proc is None:
            self.start()
        t0 = time.perf_counter()
        wire = json.dumps({"cmd": cmd, "request": payload}, separators=(",", ":")) + "\n"
        self.proc.stdin.write(wire)
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        dt = time.perf_counter() - t0
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"persistent worker exited unexpectedly during {cmd}: {err.strip()}")
        resp = json.loads(line)
        if not resp.get("ok"):
            raise ValueError(f"persistent worker rejected {cmd}: {resp.get('error')}")
        self.calls += 1
        it = resp["internal_timing_ms"]
        rust_parse_s = it["parse_ms"] / 1000.0
        rust_sat_s = it["saturate_ms"] / 1000.0
        rust_exp_s = it["explain_ms"] / 1000.0
        rust_total_s = rust_parse_s + rust_sat_s + rust_exp_s
        self.timing["ipc_roundtrip_total_s"] += dt
        self.timing["rust_parse_s"] += rust_parse_s
        self.timing["rust_saturate_s"] += rust_sat_s
        self.timing["rust_explain_s"] += rust_exp_s
        self.timing["ipc_and_json_overhead_s"] += max(0.0, dt - rust_total_s)
        return resp["graph"], it

    def close(self):
        if self.proc is None:
            return 0.0
        t0 = time.perf_counter()
        try:
            if self.proc.poll() is None:
                self.proc.stdin.write('{"cmd":"shutdown"}\n')
                self.proc.stdin.flush()
                self.proc.stdout.readline()
                self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()
            self.proc.wait(timeout=5)
        finally:
            for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
                if stream is not None:
                    stream.close()
            self.proc = None
        dt = time.perf_counter() - t0
        self.timing["worker_shutdown_s"] += dt
        return dt

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False
