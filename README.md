# NEXT PLAY

**Every game. Every great moment. One intelligent clipping studio.**

Windows-first desktop AI gaming video production studio.

## Current Status — Phase 1 (Working Foundation)

| Feature                        | Status          |
|--------------------------------|-----------------|
| Dark modern PySide6 UI         | Working         |
| Project management (SQLite)    | Working         |
| Video import + FFprobe probe   | Working         |
| Video preview (Qt Multimedia)  | Working         |
| Accurate trim + H.264 export   | Working         |
| Settings + Diagnostics         | Working         |
| Highlight discovery            | Not started     |
| Creative Director / TTS / Captions | Not started |

## Requirements

- Python 3.10+
- FFmpeg + FFprobe on PATH (or configure in Settings)
- Windows 10/11 recommended (Linux/macOS also run for development)

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

## Phase 1 Acceptance Test

1. Launch the app.
2. Go to **Video Import** → create a project.
3. Browse and select a real gameplay recording (MP4/MKV/…).
4. Confirm metadata appears.
5. In **Clip Editor** set start / end times and export.
6. A valid H.264/AAC MP4 is written to the exports folder and recorded in the database.

## Project Layout

```
nextplay/
├── main.py
├── requirements.txt
├── nextplay/
│   ├── app.py
│   ├── core/          # config, database
│   ├── video/         # FFmpeg wrappers
│   ├── ui/            # main window + styles
│   └── workers/
├── data/              # DB, exports, logs (created at runtime)
└── tests/
```

## Development Phases

- **Phase 1** — Foundation (this release)
- **Phase 2** — Analysis engine (chunked frame/audio/scene detection)
- **Phase 3** — Creative Director
- **Phase 4** — Short-form production (captions, VO, effects)
- **Phase 5** — Advanced + Content Studio
- **Phase 6** — Packaging & release

## License

Proprietary / All rights reserved for now.
