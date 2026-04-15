# MD Overlay

A gameplay assistant overlay for Yu-Gi-Oh! Master Duel that provides real-time play suggestions based on your board state.

## Features

- **OCR Board Reading**: Automatically reads cards on field and in hand using Tesseract OCR
- **Play Suggestions**: Shows optimal plays based on known archetype combo lines
- **Card Highlighting**: Highlights suggested cards on screen with priority colors
- **Hand Trap Awareness**: Toggle expected hand traps to adjust suggestions
- **Branching Logic**: Click outcomes (Resolved/Ash'd/Negated/Nibiru) to see follow-up plays
- **Combo Continuation**: Shows next steps when plays resolve successfully
- **Recovery Plays**: Shows recovery options when interrupted
- **Master Duel Banlist**: Filters suggestions based on MD-specific banlist (differs from TCG/OCG)
- **Deck Selection**: Auto-detect or manually select your archetype

## Supported Archetypes

Snake-Eye, Tenpai Dragon, Yubel, Branded/Despia, Labrynth, Kashtira, Sky Striker, Spright, Tearlaments, Vanquish Soul, Rescue-ACE, Marincess, Floowandereeze, K9, Kewl Tune, Dracotail, and more.

## Requirements

- Windows 10/11
- Python 3.11+
- Tesseract OCR
- Yu-Gi-Oh! Master Duel

## Installation

1. **Install Tesseract OCR**:
   ```
   winget install UB-Mannheim.TesseractOCR
   ```

2. **Clone and setup**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/md-overlay.git
   cd md-overlay
   setup.bat
   ```

3. **Run the overlay**:
   ```bash
   launch_overlay.bat
   ```

## Steam Integration

Add this to Master Duel's Steam launch options to auto-start the overlay:
```
cmd /c start "" /d "PATH\TO\md-overlay" launch_overlay.bat & %command%
```

## Hotkeys

- `Ctrl+Shift+O`: Toggle overlay visibility
- `Ctrl+Shift+R`: Refresh suggestions
- `Ctrl+Shift+H`: Toggle card highlights

## Usage

1. Start Master Duel and enter a duel
2. Launch the overlay
3. Select your deck archetype (or use Auto-Detect)
4. Toggle expected hand traps the opponent might have
5. Click outcome buttons on suggestions to see branching plays

## Commands

```bash
# Run overlay
python main.py overlay

# Build play pattern database
python main.py scrape

# Test OCR on current screen
python main.py test-ocr

# Calibrate OCR zones
python main.py calibrate --save

# View database statistics
python main.py stats
```

## Master Duel Banlist

The overlay filters all suggestions through the Master Duel banlist:
- **Forbidden** cards are excluded from suggestions
- **Limited** cards show `[MD] LIMITED (1 copy)` warning
- **Semi-Limited** cards show `[MD] SEMI-LIMITED (2 copies)` warning

This differs from TCG/OCG - for example, Maxx "C" is unlimited in Master Duel.

## License

MIT
