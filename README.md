# PhantomLayer 👻

A lightweight always-on-top image overlay tool for Windows. Drop any image or GIF onto your screen and keep it floating above everything else — useful for referencing artwork, anatomy, poses, UI mockups, or anything you want to trace or compare while working in another app.

---

## ✨ Features

- **Always-on-top overlays** — images float above any window
- **GIF support** — animated GIFs play in real time
- **Drag & drop** — just drop an image file onto the panel
- **Resize & rotate** — drag to resize, drag to rotate around the image center
- **Opacity control** — fade the overlay to see through it
- **Corner radius** — round the image corners
- **Flip** — horizontal and vertical mirror
- **Lock** — freeze all overlays so they don't interfere with clicks
- **Save / Load sessions** — save your overlay layout and restore it later
- **Layer control** — reorder overlays above or below each other
- **Duplicate** — clone any overlay instantly
- **Glassmorphism UI** — frosted glass interface using native Windows blur

---

## 🖥️ Requirements

- Windows 10 / 11
- Python 3.10+
- PyQt6

```bash
pip install PyQt6
```

---

## 🚀 Running from source

```bash
python main.py
```

---

## 📦 Building an executable

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --icon=logo.ico --add-data "*.png;." --add-data "logo.ico;." --name "PhantomLayer" main.py
```

The built `.exe` will be in the `dist/` folder.

---

## 🎮 How to use

| Action | How |
|---|---|
| Add image | Click ➕ or drag & drop a file onto the panel |
| Move overlay | Drag the image |
| Resize | Drag the resize button (bottom right of toolbar) |
| Rotate | Drag the rotate button left/right |
| Opacity / Radius | Click ⚙️ settings on the toolbar |
| Lock all | Click 🔒 — overlays become click-through |
| Hide all | Click 👁️ |
| Save session | Click 💾 → Save |
| Load session | Click 💾 → click load next to a save |

---

## 📁 Project structure

```
PhantomLayer/
├── main.py          # Main application
├── logo.ico         # App icon
├── *.png            # UI icons
├── requirements.txt
└── saves.json       # Auto-generated when you save a session
```

---

## 📄 License

MIT — do whatever you want with it.
