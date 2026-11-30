# NEXT PLAY — Feature Status Report

**Date:** 2026-11-30  
**Version:** 0.1.0 (Phase 1)

## Phase 1 — Working Foundation

| Component                    | Status                  | Notes                                      |
|-----------------------------|-------------------------|--------------------------------------------|
| Project management (SQLite) | Working and tested      | create / list / get / source tracking      |
| Video import                | Working and tested      | FFprobe metadata                           |
| Video preview               | Implemented             | Qt Multimedia (needs display for full test)|
| Clip trim + export          | Working and tested      | H.264/AAC MP4, accurate timestamps         |
| Settings                    | Working                 | FFmpeg paths, export dir                   |
| Diagnostics                 | Working                 | FFmpeg / FFprobe / SQLite checks           |
| Dark theme UI shell         | Working                 | Neon purple / electric blue branding       |
| Background export worker    | Working                 | QThread                                    |
| Automated tests             | Working and tested      | 5/5 pytest passed                          |
| Headless demo pipeline      | Working and tested      | scripts/phase1_demo.py                     |

## Later Phases (not started)

| Phase | Scope                                      | Status          |
|-------|--------------------------------------------|-----------------|
| 2     | Chunk analysis, audio/motion, ranking      | Not implemented |
| 3     | Creative Director, hooks, narration        | Not implemented |
| 4     | Captions, VO, effects, vertical crop       | Not implemented |
| 5     | Memes, Content Studio, batch               | Not implemented |
| 6     | Packaging, installer, hardware optim       | Not implemented |

## Known limitations (Phase 1)

- No game-specific recognition yet (generic only).
- Preview relies on Qt Multimedia codecs available on the host.
- Software encoding only (libx264); no NVENC/QSV yet.
- Single video per project in current schema (easy to extend).
- Linux sandbox used for development; target remains Windows desktop.
