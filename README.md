# DCF / CSMA-CA Simulator

A clean, event-driven (slot-stepped) simulator for the IEEE 802.11 **DCF /
CSMA-CA** contention mechanism. It models the core competitive behaviour only —
DIFS, backoff countdown, **backoff freezing** (residual backoff), collisions,
retransmissions and ACK reception — and is organised as a small, well-separated
Python package.

---

## Project structure

```
Project/
├── dcf_csma/                 # the simulator package
│   ├── __init__.py           # public API
│   ├── __main__.py           # enables `python -m dcf_csma`
│   ├── config.py             # Config: timing + backoff parameters
│   ├── station.py            # Station and PacketResult data models
│   ├── traffic.py            # arrival/backoff/stop policies (deterministic & random)
│   ├── simulator.py          # the slot-stepped contention engine
│   ├── scenarios.py          # builders: Question-1 scenario + input-file loader
│   ├── reporting.py          # Part 1 report formatting
│   ├── experiments.py        # Part 2 random experiment grid
│   ├── analysis.py           # pandas/matplotlib: aggregate seeds, CSVs + charts
│   └── cli.py                # argparse command-line interface
├── data/
│   └── scenario1.txt         # deterministic input file (Question 1)
├── results/                  # generated: results_*.csv + figures/*.png
├── tests/
│   └── test_scenario1.py     # locks in the Question-1 timeline
├── Report.pdf      # the written project report
├── main.py                   # convenience entry point
└── README.md
```

The engine (`simulator.py`) is fully decoupled from _traffic_ (`traffic.py`):
the **same** engine drives both the deterministic scenario and the random
experiments — only the arrival/backoff/stop policy changes.

---

## Running

Requires only Python 3 (tested on 3.13); no third-party packages.

```bash
# Part 1 – reproduce the hand-worked "Question 1" scenario
py main.py scenario
py -m dcf_csma scenario            # equivalent

# Deterministic mode – read arrivals + backoff lists from a file
py main.py deterministic data/scenario1.txt

# Part 2 – random N x CWmin experiment grid
py main.py random                  # fresh random seed each run (prints it)
py main.py random --seed 0         # reproducible
py main.py random --N 5 10 20 --cw 4 8 16 32 --packets 1000 --interarrival 25

# Part 2 analysis – averages over seeds, writes results/ CSVs + charts
py main.py analyze --seeds 5       # requires numpy, pandas, matplotlib

# Tests
py tests/test_scenario1.py         # or: pytest
```

`analyze` produces `results/results_mean.csv` and five figures in
`results/figures/`, which are the basis for the written report
(`DCF_CSMA_Report.docx`).

### Deterministic input file ([`data/scenario1.txt`](data/scenario1.txt))

```
DIFS   2
T_DATA 4
T_ACK  1
# id  arrival  backoff1 backoff2 ...
A   0   2 3 3
B   1   1 1 4
C   3   1 3
D  12   2 4
```

`backoffN` is the value used the N-th time a station has to **defer /
retransmit**. A _fresh_ packet that arrives to an idle medium transmits right
after DIFS and consumes **no** backoff value.

---

## Model

All times are integer "slots". `DIFS`, `T_DATA`, `T_ACK` are configurable
(scenario uses 2 / 4 / 1).

| Flowchart branch                                                                | Implementation                                                       |
| ------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| medium idle? → **yes** → wait IFS → still idle? → **yes** → transmit            | _fresh-packet rule_: transmit immediately after DIFS, **no** backoff |
| medium idle? → **no** (or went busy during IFS) → wait until tx ends → wait IFS | station defers; DIFS restarts after the busy period                  |
| → still idle? → **yes** → exponential backoff → transmit                        | deferred station draws a backoff and counts it down                  |

Additional rules:

- **Freezing / residual backoff** (`bo_r`) – when another station starts
  transmitting, still-counting stations freeze their remaining backoff and
  resume it after the next idle + DIFS.
- **Collision** – two or more stations transmitting in the same slot collide:
  DATA occupies the medium for `T_DATA`, no ACK, and every colliding station
  advances to its next backoff value.
- **Success** – a lone transmitter sends DATA (`T_DATA`) then receives an ACK
  (`T_ACK`).
- **Random mode** uses Binary Exponential Backoff: CW starts at `CWmin` and
  doubles per collision up to `CWmax` (1024); a packet is dropped after
  `retry_limit` (7) collisions. Each station offers Poisson traffic with at most
  one outstanding packet.

Metric definitions: `P_collision = collided_attempts / total_attempts` (each
station in a k-way collision counts as one collided attempt);
`delay = ACK_received − arrival`; DIFS and backoff count as idle channel time.

---

## Part 1 result (matches the manual analysis exactly)

```
Time  Event     Stations   Result
   2  transmit  A          success      (DATA 2-6,  ACK 6-7)
  10  transmit  B,C        collision    (DATA 10-14, no ACK)
  17  transmit  B          success      (DATA 17-21, ACK 21-22)
  25  transmit  D          success      (DATA 25-29, ACK 29-30)
  33  transmit  C          success      (DATA 33-37, ACK 37-38)

Residual backoff : C froze at 2 (t=17), C froze at 1 (t=25), D froze at 1 (t=17)
Delays           : A=7, B=21, C=35, D=18   (avg 20.25)
Utilization      : success 20 (52.6%), collision 4 (10.5%), idle 14 (36.8%), total 38
P_collision      : 2/6 = 0.333  (1 collision event)
```

`tests/test_scenario1.py` asserts every one of these values.

---

## Part 2 results (random mode, ≥1000 packets, `--seed 0`, interarrival 25)

```
  N  CWmin  Success  CollEv  Attempts  P_coll  AvgDelay  AvgReTx  Succ%  Coll%  Idle%
  5      4     1000     266      1559   0.359     30.22     0.56   44.7    9.5   45.8
  5      8     1000     169      1354   0.261     30.02     0.35   44.9    6.1   49.0
  5     16     1000     120      1248   0.199     32.29     0.25   43.8    4.2   52.0
  5     32     1000      87      1175   0.149     36.84     0.17   40.1    2.8   57.1
 10      4      998     409      1927   0.482     80.94     0.91   44.2   14.5   41.3
 10      8     1000     287      1645   0.392     76.99     0.62   45.7   10.5   43.8
 10     16     1000     248      1542   0.351     85.69     0.53   45.0    8.9   46.0
 10     32     1000     161      1341   0.254     85.23     0.33   44.6    5.7   49.7
 20      4      979     587      2353   0.584    128.39     1.29   40.0   19.2   40.8
 20      8      990     479      2083   0.525    138.09     1.04   41.6   16.1   42.4
 20     16      998     370      1836   0.456    169.55     0.78   43.2   12.8   44.0
 20     32     1000     289      1631   0.387    187.54     0.59   43.3   10.0   46.6
```

By default the grid uses a **fresh random seed each run** (printed so you can
reproduce it with `--seed <n>`). Individual numbers vary run-to-run; the trends
are stable.
