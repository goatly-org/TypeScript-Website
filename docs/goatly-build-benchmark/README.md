# Build benchmark: Gatsby 5.16.1 vs goatly 0.3.0

This branch builds the site with [goatly](https://www.npmjs.com/package/goatly) 0.3.0 instead of
Gatsby 5.16.1. The benchmark builds the same site with both tools, on the same machine and with the same
content: 920 pages, translations included. Each tool ran 5 times in each scenario. The two tools took
turns, and which one went first alternated, so slow drift of the machine affects both alike.

| Scenario (median of the runs) | Gatsby 5.16.1 | goatly 0.3.0 | Speed-up | Gatsby peak memory (RSS) | goatly peak memory (RSS) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cold build: no `.cache`, no `public`, no Twoslash cache (as on CI) | 224.7 s | **158.4 s** | **1.42×** | 5,795 MB | **2,953 MB** |
| Cold build with the Twoslash cache kept (code samples already compiled) | 78.5 s | **36.4 s** | **2.16×** | 5,044 MB | **2,321 MB** |
| Rebuild with nothing changed (`.cache` and `public` kept) | 13.9 s | **4.2 s** | **3.35×** | 3,088 MB | **1,207 MB** |

goatly builds the site faster in every scenario, with half of Gatsby's peak memory or less. The cold
build gains least. Most of its time goes to the Twoslash code samples: gatsby-remark-shiki-twoslash compiles
about 1,400 TypeScript samples, the same work with both tools, and caches the results in
`node_modules/.cache/twoslash`. With that cache kept, the build work itself is what's left, and
goatly is 2.16× faster. A rebuild with nothing changed takes 4.2 s instead of 13.9 s.

## What was measured

Each run executes `gatsby build` in `packages/typescriptlang-org`, through the package's own entry
point (`node_modules/gatsby/dist/bin/gatsby.js` for Gatsby, `node_modules/gatsby/bin/goatly.js` for
goatly), with `CI=true` and Gatsby's telemetry off.

| Scenario | Before each run |
| --- | --- |
| Cold build | `.cache`, `public` and the Twoslash cache are deleted. This is what CI does on every build. |
| Cold build, Twoslash cache kept | `.cache` and `public` are deleted, and the Twoslash cache from the previous build is kept. |
| Rebuild with nothing changed | Nothing is deleted. An untimed build runs first, so every timed run starts from a complete previous build. Both tools then skip rendering the 920 unchanged pages. |

- **Wall time**: from start to exit.
- **CPU time**: user plus system time of every process the build started (`RUSAGE_CHILDREN`). Both
  tools wait for all of their processes, so all of them are counted.
- **Peak memory**: the highest total RSS of all of the build's processes, sampled every 0.25 s from
  `/proc`. Gatsby runs a main process and three query worker processes. goatly runs a launcher that
  restarts Node with a larger heap, one main process with worker threads, and a bundler child
  process.
  - RSS counts memory that processes share, such as Node's own code, once for each process. That adds
    a little to Gatsby's figure.
  - For the two cold scenarios, the tables also give PSS, which splits shared memory between the
    processes. PSS was sampled every 2 s, which is too seldom for rebuilds that last a few seconds.
- **Heap limits**: as on a CI runner with 16 GB of memory, like GitHub's standard Linux runner. There
  Node gives every process a 4 GB heap limit, so Gatsby's processes ran with
  `--max-old-space-size=4096`. goatly was left to its defaults: it restarts Node with a heap limit of
  75% of the memory and sizes its worker threads itself.

### Machine and versions

- **Machine**: a Linux cloud sandbox with 4 vCPUs and 13.4 GB of memory for its container.
  Node's default heap limit there is 2.2 GB.
- **Node** 24.23.0 and **pnpm** 10.30.3.
- **Gatsby 5.16.1** at bfee36f, this branch's base. `NODE_OPTIONS` was `--use-openssl-ca --max-old-space-size=4096`.
- **goatly 0.3.0** at f5557a1, with this branch's patch (`patches/goatly@0.3.0.patch`).
  `NODE_OPTIONS` was `--use-openssl-ca`. `--use-openssl-ca` is the sandbox's TLS setting and plays no
  part in the builds.

Both checkouts hold the same translations (from TypeScript-Website-localizations) and the same
generated files. TypeScript 6.0.3, React 18.3.1, sass 1.108.2, shiki-twoslash 3.1.2 and
remark-shiki-twoslash 3.1.3 are the same versions in both.

## Results of each scenario

### Cold build: no `.cache`, no `public`, no Twoslash cache (as on CI)

| 5 runs each | Gatsby 5.16.1 | goatly 0.3.0 | goatly vs Gatsby |
| --- | ---: | ---: | ---: |
| Wall time, median | 224.7 s | 158.4 s | 70% |
| Wall time, mean ± standard deviation | 224.5 ± 2.0 s | 159.2 ± 2.5 s |  |
| Wall time, fastest – slowest | 222.2 – 227.4 s | 156.8 – 162.8 s |  |
| CPU time (user + system), median | 627.7 s | 482.5 s | 77% |
| Peak memory, RSS of all processes, median | 5,795 MB | 2,953 MB | 51% |
| Peak memory, PSS of all processes, median | 5,401 MB | 2,887 MB | 53% |
| HTML pages written | 947 | 947 |  |

Each run, in the order they ran (the tool that goes first alternates):

| Run | Gatsby wall | Gatsby CPU | Gatsby RSS | goatly wall | goatly CPU | goatly RSS |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 222.2 s | 626.5 s | 5,751 MB | 160.6 s | 487.0 s | 2,880 MB |
| 2 | 227.4 s | 627.7 s | 5,795 MB | 162.8 s | 495.9 s | 2,953 MB |
| 3 | 225.3 s | 625.5 s | 5,730 MB | 157.3 s | 480.1 s | 2,967 MB |
| 4 | 222.8 s | 631.7 s | 5,878 MB | 158.4 s | 482.5 s | 2,893 MB |
| 5 | 224.7 s | 641.5 s | 5,843 MB | 156.8 s | 479.1 s | 3,032 MB |

### Cold build with the Twoslash cache kept (code samples already compiled)

| 5 runs each | Gatsby 5.16.1 | goatly 0.3.0 | goatly vs Gatsby |
| --- | ---: | ---: | ---: |
| Wall time, median | 78.5 s | 36.4 s | 46% |
| Wall time, mean ± standard deviation | 78.6 ± 2.2 s | 36.3 ± 1.0 s |  |
| Wall time, fastest – slowest | 76.4 – 82.0 s | 35.0 – 37.8 s |  |
| CPU time (user + system), median | 176.7 s | 84.0 s | 48% |
| Peak memory, RSS of all processes, median | 5,044 MB | 2,321 MB | 46% |
| Peak memory, PSS of all processes, median | 4,730 MB | 2,266 MB | 48% |
| HTML pages written | 947 | 947 |  |

Each run, in the order they ran (the tool that goes first alternates):

| Run | Gatsby wall | Gatsby CPU | Gatsby RSS | goatly wall | goatly CPU | goatly RSS |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 77.1 s | 174.4 s | 5,199 MB | 36.6 s | 84.2 s | 2,308 MB |
| 2 | 76.4 s | 172.1 s | 5,003 MB | 35.7 s | 83.6 s | 2,348 MB |
| 3 | 78.9 s | 177.7 s | 5,184 MB | 36.4 s | 84.0 s | 2,332 MB |
| 4 | 82.0 s | 183.0 s | 5,044 MB | 37.8 s | 86.6 s | 2,321 MB |
| 5 | 78.5 s | 176.7 s | 4,969 MB | 35.0 s | 81.7 s | 2,319 MB |

### Rebuild with nothing changed (`.cache` and `public` kept)

| 5 runs each | Gatsby 5.16.1 | goatly 0.3.0 | goatly vs Gatsby |
| --- | ---: | ---: | ---: |
| Wall time, median | 13.9 s | 4.2 s | 30% |
| Wall time, mean ± standard deviation | 13.9 ± 0.8 s | 4.1 ± 0.2 s |  |
| Wall time, fastest – slowest | 12.9 – 14.7 s | 3.7 – 4.3 s |  |
| CPU time (user + system), median | 38.6 s | 6.7 s | 17% |
| Peak memory, RSS of all processes, median | 3,088 MB | 1,207 MB | 39% |
| HTML pages written | 947 | 947 |  |

Each run, in the order they ran (the tool that goes first alternates):

| Run | Gatsby wall | Gatsby CPU | Gatsby RSS | goatly wall | goatly CPU | goatly RSS |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 14.6 s | 39.6 s | 3,138 MB | 4.3 s | 7.1 s | 1,207 MB |
| 2 | 14.7 s | 39.7 s | 3,088 MB | 4.2 s | 6.7 s | 1,161 MB |
| 3 | 12.9 s | 35.1 s | 3,142 MB | 3.7 s | 5.9 s | 1,237 MB |
| 4 | 13.4 s | 36.6 s | 3,025 MB | 3.9 s | 6.1 s | 1,223 MB |
| 5 | 13.9 s | 38.6 s | 3,055 MB | 4.2 s | 6.9 s | 1,206 MB |

## With an 8 GB heap limit for both tools

An earlier series ran both tools with `--max-old-space-size=8192`, the setting of the environment it
ran in, on the migration's first commit (fc54267). It also had 5 interleaved runs in each scenario,
and gave the same picture, so the heap setting does not explain the difference.

In that series the cold builds took longer: about 7% with Gatsby and 2–4% with goatly. The likely
cause is its costlier memory sampling. It read the PSS of every process every 0.25 s, and the kernel
time this takes grows with the memory sampled, which is larger for Gatsby.

| Scenario (median of the runs) | Gatsby 5.16.1 | goatly 0.3.0 | Speed-up | Gatsby peak memory (RSS) | goatly peak memory (RSS) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cold build: no `.cache`, no `public`, no Twoslash cache (as on CI) | 239.3 s | **163.9 s** | **1.46×** | 5,584 MB | **2,903 MB** |
| Cold build with the Twoslash cache kept (code samples already compiled) | 83.9 s | **37.1 s** | **2.26×** | 4,954 MB | **2,258 MB** |
| Rebuild with nothing changed (`.cache` and `public` kept) | 13.9 s | **4.1 s** | **3.41×** | 3,052 MB | **1,152 MB** |

## Both builds produce the same site

The comparison is only meaningful if both tools build the same site. The two `public` folders were
compared after the builds:

- **Pages**: the same 947 HTML pages, with redirect pages included. Gatsby also writes an internal
  file, `_gatsby/slices/_gatsby-scripts-1.html`.
- **`<head>`**: identical on all 947 pages.
- **Visible text**: identical on 939 pages. On the other 8, a compiled code sample contains the
  absolute path of the checkout, which differed between the two folders.
- **Links**: identical on 916 pages. The others differ only in the names of hashed assets
  (`/static/name-<hash>.png` against `/assets/name-<hash>.png`) and in the random `?q=` cache-busters
  of playground links, which change with every build of either tool.
- **Sitemap**: the same 921 URLs, in a different order.
- **Web manifest and static files**: identical, apart from a license file that Gatsby's webpack
  writes next to its bundle.
- **In Chromium**: 16 pages of different kinds have the same title, headings, navigation and text in
  both builds, and client-side navigation works without a reload.
  - Gatsby's build also throws React hydration errors (minified React error #418/#423) on several of
    these pages; goatly's throws none.
- **TSConf:EU logo on /community/**: one intended difference. The migration imports the image
  properly, so goatly's build shows the logo where Gatsby's has `src="[object Module]"`.

## Caveats

- The machine is a cloud sandbox: 4 vCPUs on shared hardware. Absolute times on other machines will
  differ, and so will run-to-run variation (the standard deviations are listed above). The ratios
  between the tools are the result to rely on.
- The sandbox could not reach the VS Code Marketplace or the playground CDN, so `pnpm bootstrap` used
  stand-ins for that data. Both checkouts used the same stand-ins. They only fill in version numbers
  and download counts.
- The memory sampler adds some CPU load. It reads cheap counters every 0.25 s and the costlier PSS
  every 2 s, at the lowest CPU priority, so it mostly runs when a core is idle.
- Not measured: `gatsby develop` startup, and rebuilds after a content change.

## Reproduce

`bench.py` and `make_report.py` are in this folder. They need Linux, Python 3 and two checkouts that are
installed and bootstrapped: this branch and its base. Then run:

```bash
python3 bench.py --gatsby ../gatsby-checkout --goatly ../goatly-checkout --scenario cold --runs 5 --out results/cold.json
```

Run the same command with `--scenario cold-ts` and `--scenario warm`, then run:

```bash
python3 make_report.py results/cold.json results/cold-ts.json results/warm.json
```

`results/` holds the raw data of the series above. `results-8gb-heap/` holds the earlier series.
