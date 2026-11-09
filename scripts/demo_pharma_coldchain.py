"""
scripts/demo_pharma_coldchain
=============================
Element: L6.4 - the scripted 60-second story (also the video's backbone)

RUN
---
    python scripts/demo_pharma_coldchain.py --url localhost:8001 --speed 50

STORY (printed as a readable log)
---------------------------------
    [1] create batch VAC-PFZ-2026-L04-0091 (1 200 doses, expires 2027-03-31)
    [2] lock escrow 1 250 000 cents
    [3] transfer custody to ColdMove
    [4] replay 288 temperature readings; highlight the 42-minute excursion
    [5] arrive at HK Cold Hub -> policy quarantines the batch
    [6] clinic confirms delivery -> escrow release BLOCKED (excursion)
    [7] dispute -> arbitrator splits 40/60
    [8] recall -> forward trace: 2 clinics, 1 200 units
    [9] verify asset -> authentic but quarantined
   [10] export certificate -> offline verify

IMPLEMENTATION STEPS
--------------------
1. Each step prints "==> [n] description", then the key result in one line.
2. Read the server URL from --url; do not assume 8001.
3. --speed controls only the simulated reading cadence; consensus runs in real
   time, so keep the reading count modest (288 takes ~9 s at 50x).
4. Assert expected outcomes and exit non-zero on divergence - this script
   doubles as a smoke test in CI.
5. At the end print the three asset ids and the two URLs to open in the video.

PITFALLS
--------
* Do not hard-code tx ids; print them from the response.
* Keep the output under ~60 lines or it is unreadable on video.
"""
