#!/usr/bin/env python3
"""Build benchmark: the TypeScript website built by Gatsby and by goatly, interleaved runs.

usage: bench.py --gatsby <checkout> --goatly <checkout> --scenario <scenario> --runs N --out results.json
               [--logdir DIR]

<checkout> is the root of a TypeScript-Website checkout, installed and bootstrapped (`pnpm install`,
`pnpm bootstrap`), with the same localizations and generated files in both. The site package is
<checkout>/packages/typescriptlang-org. Linux only (reads /proc).

scenario:
  cold     no .cache, no public, no twoslash cache: what CI does on every build
  cold-ts  no .cache, no public, the twoslash cache kept (code samples already compiled)
  warm     nothing removed, nothing changed since the previous build (one untimed build first)

Each run executes `gatsby build` (the package's own bin: dist/bin/gatsby.js for Gatsby, bin/goatly.js
for goatly) in the site package and records:
  wall_s       wall-clock time
  cpu_s        user + system CPU time of the whole process tree (RUSAGE_CHILDREN: every process that
               was waited for, which is all of them for both tools)
  peak_rss_mb  highest sum of VmRSS over the process tree, sampled every 0.25 s (/proc/<pid>/status)
  peak_pss_mb  highest sum of PSS over the process tree, sampled every 2 s (/proc/<pid>/smaps_rollup;
               PSS shares pages between the processes that map them, so it does not count Node's own
               code once per process)
  pages        HTML files written to public/, leaving out Gatsby's internal public/_gatsby/

The runs alternate which tool goes first (ABBA...). The sampler runs at the lowest CPU priority, so
that it takes no CPU from the builds when they use every core.

The environment of the builds is this script's, with CI=true and GATSBY_TELEMETRY_DISABLED=1, and the
heap limits each tool gets on a CI runner with 16 GB of memory: Gatsby's processes get
--max-old-space-size=4096 (--gatsby-heap-mb), and goatly chooses its own (see NODE_OPTIONS below).
"""
import argparse, json, os, resource, shutil, signal, subprocess, sys, threading, time

ap = argparse.ArgumentParser()
ap.add_argument("--gatsby", required=True)
ap.add_argument("--goatly", required=True)
ap.add_argument("--scenario", required=True, choices=["cold", "cold-ts", "warm"])
ap.add_argument("--runs", type=int, default=5)
ap.add_argument("--out", required=True)
ap.add_argument("--logdir", default="bench-logs")
ap.add_argument("--gatsby-heap-mb", type=int, default=4096,
                help="--max-old-space-size for Gatsby's processes (0: Node's default on this machine)")
args = ap.parse_args()

SITES = {"gatsby": args.gatsby, "goatly": args.goatly}
BIN = {"gatsby": "node_modules/gatsby/dist/bin/gatsby.js", "goatly": "node_modules/gatsby/bin/goatly.js"}
os.makedirs(args.logdir, exist_ok=True)

# Heap limits as on a CI runner with 16 GB of memory (GitHub's standard Linux runner). There Node
# gives every process a 4 GB heap limit (V8's default with 15 GB of memory or more; 2 GB below that),
# which Gatsby's processes use as they are. goatly is left alone: unless a limit is chosen, it restarts
# Node with a heap limit of 75% of the memory (bin/goatly.js) and sizes its worker threads itself.
base_options = [o for o in os.environ.get("NODE_OPTIONS", "").split() if not o.startswith("--max-old-space-size")]
NODE_OPTIONS = {
    "gatsby": " ".join(base_options + ([f"--max-old-space-size={args.gatsby_heap_mb}"] if args.gatsby_heap_mb else [])),
    "goatly": " ".join(base_options),
}
ENV = {name: dict(os.environ, CI="true", GATSBY_TELEMETRY_DISABLED="1", NODE_OPTIONS=NODE_OPTIONS[name]) for name in SITES}


def tree(pid):
    """pid and all its descendants"""
    children = {}
    for p in os.listdir("/proc"):
        if not p.isdigit():
            continue
        try:
            with open(f"/proc/{p}/stat") as f:
                ppid = int(f.read().rsplit(")", 1)[1].split()[1])
            children.setdefault(ppid, []).append(int(p))
        except (OSError, ValueError, IndexError):
            pass
    out, todo = [], [pid]
    while todo:
        q = todo.pop()
        out.append(q)
        todo.extend(children.get(q, []))
    return out


def rss_kib(pids):
    total = 0
    for p in pids:
        try:
            with open(f"/proc/{p}/status") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        total += int(line.split()[1])
                        break
        except OSError:
            pass
    return total


def pss_kib(pids):
    total = 0
    for p in pids:
        try:
            with open(f"/proc/{p}/smaps_rollup") as f:
                for line in f:
                    if line.startswith("Pss:"):
                        total += int(line.split()[1])
                        break
        except OSError:
            pass
    return total


def prepare(site_root):
    site = os.path.join(site_root, "packages/typescriptlang-org")
    if args.scenario in ("cold", "cold-ts"):
        for d in (".cache", "public"):
            shutil.rmtree(os.path.join(site, d), ignore_errors=True)
    if args.scenario == "cold":
        shutil.rmtree(os.path.join(site_root, "node_modules/.cache/twoslash"), ignore_errors=True)


def count_pages(public):
    n = 0
    for d, dirs, files in os.walk(public):
        if os.path.relpath(d, public) == ".":
            dirs[:] = [x for x in dirs if x != "_gatsby"]
        n += sum(1 for f in files if f.endswith(".html"))
    return n


def run_once(name, i):
    site_root = SITES[name]
    site = os.path.join(site_root, "packages/typescriptlang-org")
    prepare(site_root)
    subprocess.run(["sync"])
    log = open(os.path.join(args.logdir, f"{args.scenario}-{name}-{i}.log"), "w")
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    t0 = time.monotonic()
    proc = subprocess.Popen(["node", BIN[name], "build"], cwd=site, env=ENV[name], stdout=log,
                            stderr=subprocess.STDOUT, start_new_session=True)
    peak = {"rss": 0, "pss": 0}
    stop = threading.Event()

    def sample():
        os.setpriority(os.PRIO_PROCESS, threading.get_native_id(), 19)
        n = 0
        while not stop.is_set():
            pids = tree(proc.pid)
            peak["rss"] = max(peak["rss"], rss_kib(pids))
            if n % 8 == 0:
                peak["pss"] = max(peak["pss"], pss_kib(pids))
            n += 1
            stop.wait(0.25)

    th = threading.Thread(target=sample, daemon=True)
    th.start()
    code = proc.wait()
    wall = time.monotonic() - t0
    stop.set()
    th.join()
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    log.close()
    # stray processes must not survive into the next run
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    r = {
        "tool": name, "run": i, "exit": code, "wall_s": round(wall, 2),
        "cpu_s": round((after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime), 1),
        "peak_rss_mb": round(peak["rss"] / 1024), "peak_pss_mb": round(peak["pss"] / 1024),
        "pages": count_pages(os.path.join(site, "public")),
    }
    print(json.dumps(r), flush=True)
    return r


def describe():
    heap = subprocess.run(["node", "-p", "Math.round(v8.getHeapStatistics().heap_size_limit / 2**20)"],
                          env=ENV["goatly"], capture_output=True, text=True).stdout.strip()
    constrained = subprocess.run(["node", "-p", "Math.round(process.constrainedMemory() / 2**20)"],
                                 capture_output=True, text=True).stdout.strip()
    versions = {}
    for name, root in SITES.items():
        with open(os.path.join(root, "packages/typescriptlang-org", "node_modules/gatsby/package.json")) as f:
            pkg = json.load(f)
        versions[name] = f"{pkg['name']}@{pkg['version']}"
        rev = subprocess.run(["git", "-C", root, "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        versions[name + "_commit"] = rev.stdout.strip()
    return {
        "node": subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip(),
        "node_options": NODE_OPTIONS,
        "node_default_heap_limit_mb": int(heap) if heap.isdigit() else heap,
        "cpus": os.cpu_count(),
        "memory_mb": int(constrained) if constrained.isdigit() else constrained,
        **versions,
    }


meta = {"scenario": args.scenario, "env": describe()}
print(json.dumps(meta), flush=True)
results = []
if args.scenario == "warm":
    # one untimed build each, so that the timed runs start from a complete previous build
    for name in SITES:
        run_once(name, 0)
for i in range(1, args.runs + 1):
    order = ["gatsby", "goatly"] if i % 2 else ["goatly", "gatsby"]
    for name in order:
        results.append(run_once(name, i))
        with open(args.out, "w") as f:
            json.dump({**meta, "results": results}, f, indent=2)
