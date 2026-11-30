# Phase 2 — Chunked Analysis Engine

## Goal
Analyse long gameplay recordings in memory-efficient time chunks, detect candidate highlight moments from real signals, rank them, and store evidence-backed candidates in SQLite.

## Architecture

```
nextplay/analysis/
├── candidate.py      # Candidate dataclass
├── audio_analyzer.py # RMS envelope + peak detection
├── frame_analyzer.py # Motion energy + scene cuts
├── detector.py       # Signal fusion → Candidate(s)
├── ranker.py         # Ranking + de-dupe
└── pipeline.py       # Orchestrator
```

## Signals (facts only)
- Audio intensity (FFmpeg PCM @ 8 kHz, RMS windows)
- Motion energy (OpenCV absdiff, low-res)
- Scene change (histogram correlation)

## Acceptance
```bash
python scripts/phase2_analysis_demo.py
python -m pytest tests/test_analysis.py -v
```

Real-signal test with intentional audio spikes produced ranked candidates with correct peak evidence.
