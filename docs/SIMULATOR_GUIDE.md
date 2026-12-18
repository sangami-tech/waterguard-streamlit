# How Water Guard generates virtual sensor readings

**Timing enhancement · mentor guide**

Use this guide with the [algorithm inventory and evaluation](HANDOVER.md) and [current test results](TEST_REPORT.md#timing-enhancement-milestone-5-review).

One virtual building has a main flow meter, five flat meters (A101–A105) and one pressure sensor. For each update, [generate_batch](../modules/simulator.py) returns seven synchronized readings with one start time and one duration. The simulation settings are educational assumptions. No physical meter data went into these probabilities or ranges.

## Why a new run looks different

Each [live session](../modules/storage.py) creates one Python `random.Random()` generator without supplying a seed. Python initializes it from available system randomness. Each valid reading moves that same generator forward. Pause keeps its state. Reset creates a fresh session and generator. A rejected reading restores the generator state and pauses the session.

Two quiet intervals can legitimately have the same flow. The program never adds noise just to force unique values. The [offline settings](../config.py) retain seed 42 for worked examples and tests, 101 for normal training data, 202 for evaluation data and 303 for the Isolation Forest itself.

## Step 1. Decide which flats are active

`_normal_flow(hour, rng)` uses the **start hour** of the selected clock. For each flat, it calls `rng.random()` for a uniform draw U in [0, 1). The flat is active if U < p. This yes-or-no decision is a Bernoulli trial with probability p. Each interval uses a new trial for each flat, in A101 to A105 order.

| Start time in IST on the selected clock | Probability p per flat per interval |
| --- | ---: |
| 00:00–06:00 and 23:00–24:00 | 0.010 (1%) |
| 06:00–09:00 and 18:00–21:00 | 0.160 (16%) |
| 09:00–18:00 and 21:00–23:00 | 0.055 (5.5%) |

Each range includes its start and excludes its end. At 09:00 the probability is 5.5%. With a probability of 1%, the chance that all five ordinary flats are idle is (1 − 0.01)⁵, about 95.1%. Seeing several quiet updates overnight is expected.

For an active flat, the program calls `round(rng.uniform(1.5, 4.5), 2)` in L/min. An idle flat returns 0.0 without a flow draw. The probability refers to one interval, so a real hour has many more opportunities to draw a new rate than a simulated hour in the demo.

## Step 2. Generate the selected scenario

The notation U(a, b) below means `rng.uniform(a, b)`, a uniform draw between a and b. The five ordinary flat flows are generated first. Only Overuse replaces one of them. The program draws the supply difference next, then draws pressure.

| Scenario | Flat flows | Added difference in L/min | Pressure in bar |
| --- | --- | --- | --- |
| Normal usage | Ordinary draws | U(−0.15, 0.15) if any flat uses water, otherwise 0 | U(2.7, 3.3) |
| Leakage | Ordinary draws | U(4, 8) | U(1.2, 1.8) |
| Suspected theft | Ordinary draws | U(4, 8) | U(2.7, 3.3) |
| Overuse | Replace A103 with round(U(16, 20), 2) | U(−0.15, 0.15) | U(2.7, 3.3) |

Manual mode uses the chosen scenario. Automatic mode repeats a 37-reading cycle with 5 normal, 5 leakage, 3 normal, 5 suspected theft, 3 normal and 16 overuse readings. Manual readings leave the automatic position unchanged.

## Step 3. Reconcile supply and recorded use

- Recorded flow R = sum of the five rounded flat flows.
- Main supply S = round(R + drawn difference, 2). Pressure also uses `round(value, 2)`.
- Reported signed gap G = S − R. [Processing](../modules/processing.py) rounds R and G to nine decimal places to limit floating-point noise. It rejects negative or non-finite sensor values.

A small negative gap can occur when simulated meter variation makes the main reading slightly smaller than the flat total. The actual meter readings stay nonnegative. An unexplained positive gap cannot prove theft.

### Reproducible example

These are the first readings from four independent offline runs. Each used `Random(42)` and 07:00 on 1 January 2026. New live sessions vary.

| Scenario | Supply (L/min) | Recorded (L/min) | Gap (L/min) | Pressure (bar) |
| --- | ---: | ---: | ---: | ---: |
| Normal usage | 2.45 | 2.33 | 0.12 | 2.75 |
| Leakage | 9.90 | 2.33 | 7.57 | 1.25 |
| Suspected theft | 9.90 | 2.33 | 7.57 | 2.75 |
| Overuse | 21.78 | 21.90 | −0.12 | 2.95 |

The two loss examples have the same gap. Pressure provides additional evidence after the gap exceeds 2 L/min for three consecutive readings. Pressure below 2 bar supports suspected leakage. Otherwise the app reports suspicious water loss. The [detector](../modules/detector.py) and the [model](../modules/model.py) never use the scenario label to decide the result.

## Step 4. Turn flow into litres

The [session clock](../modules/timing.py) schedules an update about every two real seconds. Each accepted interval has one flow rate per meter. Volume in litres = flow in L/min × elapsed minutes.

| Clock | Interval | Example at 6 L/min |
| --- | --- | ---: |
| Real-Time Mode | Active elapsed seconds ÷ 60 | 6 × 2 ÷ 60 = 0.20 L |
| Real-Time Mode after a delayed update | 3.25 active seconds ÷ 60 | 6 × 3.25 ÷ 60 = 0.325 L |
| Accelerated Demo Mode | 2 simulated minutes | 6 × 2 = 12 L |

Real-Time Mode starts a fresh time interval when you resume. Demo mode continues from its last simulated timestamp. The app excludes paused time. It assumes constant flow over each accepted interval. A long delay while running may therefore give one reading more weight in real time.

Each meter has a daily total and a session total. For a new increment, add the prior rounding remainder, round the updated total to nine decimals, then carry forward the part of the increment that the rounded total omitted. This prevents rounding each two-second interval in the same direction. For example, 750 readings at 20 L/min over 25 active minutes give exactly 500 L. Only the next positive use exceeds the limit.

When an interval crosses midnight, the processor splits its litres by the duration on each date. At 6 L/min from 23:59:59 to 00:00:01, each day receives 0.10 L. A pause across midnight adds no water. The previous day’s total stays in earlier readings and the session total continues.

For a short demonstration, A103 at 16–20 L/min adds 32–40 L per accelerated step. Sixteen such steps on one day add 512–640 L. In real time, the same 16 updates at exactly two seconds each add about 8.53–10.67 L. The daily limit stays at 500 L in both modes.

See [M3 test evidence](TEST_REPORT.md#timing-enhancement-milestone-3-review) for the controlled checks and their limits.
