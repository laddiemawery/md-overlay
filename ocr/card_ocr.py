"""
Card OCR System for Master Duel

Uses OCR to read card names and board state from Master Duel screenshots.
"""

import cv2
import numpy as np
from PIL import Image
import mss
from dataclasses import dataclass
from typing import Optional
from pathlib import Path
import json

# Using Tesseract for OCR (EasyOCR requires PyTorch)
import pytesseract
USING_EASYOCR = False


@dataclass
class CardZone:
    """Represents a zone on the game board."""
    name: str
    x: int
    y: int
    width: int
    height: int


@dataclass
class DetectedCard:
    """A card detected by OCR."""
    name: str
    confidence: float
    zone: str
    position: tuple[int, int]  # x, y on screen


@dataclass
class BoardState:
    """Current state of the game board."""
    player_monsters: list[DetectedCard]
    player_spells: list[DetectedCard]
    opponent_monsters: list[DetectedCard]
    opponent_spells: list[DetectedCard]
    graveyard: list[str]
    banished: list[str]
    hand: list[DetectedCard]


class MasterDuelOCR:
    """OCR system for reading Master Duel game state."""

    # Default zone coordinates for 1920x1080 resolution
    # These need calibration for different resolutions
    DEFAULT_ZONES_1080P = {
        # Player's monster zones (5 main + 2 extra monster zones)
        "p_monster_1": CardZone("p_monster_1", 520, 520, 120, 140),
        "p_monster_2": CardZone("p_monster_2", 660, 520, 120, 140),
        "p_monster_3": CardZone("p_monster_3", 800, 520, 120, 140),
        "p_monster_4": CardZone("p_monster_4", 940, 520, 120, 140),
        "p_monster_5": CardZone("p_monster_5", 1080, 520, 120, 140),
        "p_extra_l": CardZone("p_extra_l", 590, 380, 120, 140),
        "p_extra_r": CardZone("p_extra_r", 1010, 380, 120, 140),

        # Player's spell/trap zones
        "p_spell_1": CardZone("p_spell_1", 520, 680, 120, 140),
        "p_spell_2": CardZone("p_spell_2", 660, 680, 120, 140),
        "p_spell_3": CardZone("p_spell_3", 800, 680, 120, 140),
        "p_spell_4": CardZone("p_spell_4", 940, 680, 120, 140),
        "p_spell_5": CardZone("p_spell_5", 1080, 680, 120, 140),

        # Opponent's monster zones
        "o_monster_1": CardZone("o_monster_1", 520, 240, 120, 140),
        "o_monster_2": CardZone("o_monster_2", 660, 240, 120, 140),
        "o_monster_3": CardZone("o_monster_3", 800, 240, 120, 140),
        "o_monster_4": CardZone("o_monster_4", 940, 240, 120, 140),
        "o_monster_5": CardZone("o_monster_5", 1080, 240, 120, 140),
        "o_extra_l": CardZone("o_extra_l", 590, 380, 120, 140),
        "o_extra_r": CardZone("o_extra_r", 1010, 380, 120, 140),

        # Opponent's spell/trap zones
        "o_spell_1": CardZone("o_spell_1", 520, 100, 120, 140),
        "o_spell_2": CardZone("o_spell_2", 660, 100, 120, 140),
        "o_spell_3": CardZone("o_spell_3", 800, 100, 120, 140),
        "o_spell_4": CardZone("o_spell_4", 940, 100, 120, 140),
        "o_spell_5": CardZone("o_spell_5", 1080, 100, 120, 140),

        # Hand zone (approximate - hand is dynamic)
        "hand": CardZone("hand", 400, 900, 1120, 160),

        # Graveyard zones
        "p_graveyard": CardZone("p_graveyard", 1220, 680, 100, 120),
        "o_graveyard": CardZone("o_graveyard", 320, 100, 100, 120),

        # Banished zones
        "p_banished": CardZone("p_banished", 1340, 680, 100, 120),
        "o_banished": CardZone("o_banished", 200, 100, 100, 120),

        # Card detail popup (when hovering)
        "card_detail": CardZone("card_detail", 50, 200, 300, 420),
        "card_name_area": CardZone("card_name_area", 50, 200, 300, 50),
    }

    def __init__(self, resolution: tuple[int, int] = (1920, 1080)):
        self.resolution = resolution
        self.zones = self._scale_zones(resolution)
        self.card_database = self._load_card_database()

        # Configure Tesseract path for Windows
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

        self.sct = mss.mss()

    def _scale_zones(self, resolution: tuple[int, int]) -> dict[str, CardZone]:
        """Scale zone coordinates for different resolutions."""
        scale_x = resolution[0] / 1920
        scale_y = resolution[1] / 1080

        scaled = {}
        for name, zone in self.DEFAULT_ZONES_1080P.items():
            scaled[name] = CardZone(
                name=zone.name,
                x=int(zone.x * scale_x),
                y=int(zone.y * scale_y),
                width=int(zone.width * scale_x),
                height=int(zone.height * scale_y)
            )
        return scaled

    def _load_card_database(self) -> dict:
        """Load card name database for fuzzy matching."""
        db_path = Path(__file__).parent.parent / "data" / "cards" / "card_names.json"
        if db_path.exists():
            with open(db_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def capture_screen(self, monitor_num: int = 1) -> np.ndarray:
        """Capture the current screen."""
        monitor = self.sct.monitors[monitor_num]
        screenshot = self.sct.grab(monitor)
        img = np.array(screenshot)
        # Convert BGRA to BGR
        return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)

    def capture_zone(self, screen: np.ndarray, zone: CardZone) -> np.ndarray:
        """Extract a specific zone from the screen."""
        return screen[zone.y:zone.y+zone.height, zone.x:zone.x+zone.width]

    def preprocess_for_ocr(self, img: np.ndarray) -> np.ndarray:
        """Preprocess image for better OCR accuracy."""
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # Apply adaptive thresholding
        thresh = cv2.adaptiveThreshold(
            gray, 255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11, 2
        )

        # Denoise
        denoised = cv2.fastNlMeansDenoising(thresh, None, 10, 7, 21)

        # Scale up for better OCR
        scaled = cv2.resize(denoised, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)

        return scaled

    def read_text(self, img: np.ndarray) -> list[tuple[str, float]]:
        """Read text from image using OCR."""
        processed = self.preprocess_for_ocr(img)

        # Use Tesseract
        text = pytesseract.image_to_string(processed, config='--psm 6')
        # Tesseract doesn't return confidence per word easily
        return [(text.strip(), 0.8)] if text.strip() else []

    def detect_card_in_zone(self, screen: np.ndarray, zone: CardZone) -> Optional[DetectedCard]:
        """Detect a card in a specific zone."""
        zone_img = self.capture_zone(screen, zone)

        # Check if zone has a card (not empty)
        if not self._zone_has_card(zone_img):
            return None

        # Read card name
        texts = self.read_text(zone_img)

        if not texts:
            return None

        # Get best match
        best_text, confidence = texts[0]

        # Try to match to known card name
        matched_name = self._match_card_name(best_text)

        return DetectedCard(
            name=matched_name or best_text,
            confidence=confidence,
            zone=zone.name,
            position=(zone.x, zone.y)
        )

    def _zone_has_card(self, zone_img: np.ndarray) -> bool:
        """Check if a zone contains a card based on visual features."""
        # Check if the zone has enough non-uniform content
        gray = cv2.cvtColor(zone_img, cv2.COLOR_BGR2GRAY)
        std_dev = np.std(gray)

        # Empty zones tend to have low standard deviation
        return std_dev > 30

    def _match_card_name(self, ocr_text: str) -> Optional[str]:
        """Match OCR text to known card names using fuzzy matching."""
        if not self.card_database:
            return None

        from rapidfuzz import fuzz, process

        # Get best match from database
        cards = list(self.card_database.keys())
        result = process.extractOne(ocr_text, cards, scorer=fuzz.ratio)

        if result and result[1] > 70:  # 70% similarity threshold
            return result[0]

        return None

    def read_board_state(self) -> BoardState:
        """Read the complete board state."""
        screen = self.capture_screen()

        player_monsters = []
        player_spells = []
        opponent_monsters = []
        opponent_spells = []

        # Read player's monster zones
        for i in range(1, 6):
            card = self.detect_card_in_zone(screen, self.zones[f"p_monster_{i}"])
            if card:
                player_monsters.append(card)

        # Read player's extra monster zones
        for pos in ["l", "r"]:
            card = self.detect_card_in_zone(screen, self.zones[f"p_extra_{pos}"])
            if card:
                player_monsters.append(card)

        # Read player's spell/trap zones
        for i in range(1, 6):
            card = self.detect_card_in_zone(screen, self.zones[f"p_spell_{i}"])
            if card:
                player_spells.append(card)

        # Read opponent's monster zones
        for i in range(1, 6):
            card = self.detect_card_in_zone(screen, self.zones[f"o_monster_{i}"])
            if card:
                opponent_monsters.append(card)

        # Read opponent's extra monster zones
        for pos in ["l", "r"]:
            card = self.detect_card_in_zone(screen, self.zones[f"o_extra_{pos}"])
            if card:
                opponent_monsters.append(card)

        # Read opponent's spell/trap zones
        for i in range(1, 6):
            card = self.detect_card_in_zone(screen, self.zones[f"o_spell_{i}"])
            if card:
                opponent_spells.append(card)

        # Read hand
        hand = self._read_hand(screen)

        return BoardState(
            player_monsters=player_monsters,
            player_spells=player_spells,
            opponent_monsters=opponent_monsters,
            opponent_spells=opponent_spells,
            graveyard=[],  # Would need to click to see
            banished=[],
            hand=hand
        )

    def _read_hand(self, screen: np.ndarray) -> list[DetectedCard]:
        """Read cards in hand - more complex due to variable positioning."""
        hand_zone = self.zones["hand"]
        hand_img = self.capture_zone(screen, hand_zone)

        # Detect individual cards in hand using edge detection
        cards = []

        gray = cv2.cvtColor(hand_img, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)

        # Find contours that might be cards
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        card_contours = []
        for contour in contours:
            x, y, w, h = cv2.boundingRect(contour)
            aspect_ratio = h / w if w > 0 else 0

            # Cards have roughly 1.4:1 aspect ratio
            if 1.2 < aspect_ratio < 1.6 and w > 50 and h > 70:
                card_contours.append((x, y, w, h))

        # Sort by x position (left to right)
        card_contours.sort(key=lambda c: c[0])

        for i, (x, y, w, h) in enumerate(card_contours):
            card_img = hand_img[y:y+h, x:x+w]
            texts = self.read_text(card_img)

            if texts:
                name, conf = texts[0]
                matched = self._match_card_name(name)
                cards.append(DetectedCard(
                    name=matched or name,
                    confidence=conf,
                    zone=f"hand_{i}",
                    position=(hand_zone.x + x, hand_zone.y + y)
                ))

        return cards

    def read_card_detail(self) -> Optional[str]:
        """Read card name from the detail popup (when hovering over a card)."""
        screen = self.capture_screen()
        name_zone = self.zones["card_name_area"]
        name_img = self.capture_zone(screen, name_zone)

        texts = self.read_text(name_img)
        if texts:
            name, _ = texts[0]
            return self._match_card_name(name) or name

        return None

    def calibrate_zones(self, screen: Optional[np.ndarray] = None):
        """Interactive zone calibration tool."""
        if screen is None:
            screen = self.capture_screen()

        # Create a copy for drawing
        display = screen.copy()

        # Draw current zones
        for name, zone in self.zones.items():
            color = (0, 255, 0) if name.startswith("p_") else (0, 0, 255)
            cv2.rectangle(
                display,
                (zone.x, zone.y),
                (zone.x + zone.width, zone.y + zone.height),
                color, 2
            )
            cv2.putText(
                display, name,
                (zone.x, zone.y - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1
            )

        # Show calibration window
        cv2.imshow("Zone Calibration", display)
        cv2.waitKey(0)
        cv2.destroyAllWindows()

    def save_zone_config(self, path: str):
        """Save current zone configuration."""
        config = {}
        for name, zone in self.zones.items():
            config[name] = {
                "x": zone.x,
                "y": zone.y,
                "width": zone.width,
                "height": zone.height
            }

        with open(path, 'w') as f:
            json.dump(config, f, indent=2)

    def load_zone_config(self, path: str):
        """Load zone configuration from file."""
        with open(path, 'r') as f:
            config = json.load(f)

        for name, data in config.items():
            self.zones[name] = CardZone(
                name=name,
                x=data["x"],
                y=data["y"],
                width=data["width"],
                height=data["height"]
            )


if __name__ == "__main__":
    ocr = MasterDuelOCR()

    print("Capturing screen in 3 seconds...")
    import time
    time.sleep(3)

    # Calibration mode
    ocr.calibrate_zones()

    # Read board state
    state = ocr.read_board_state()

    print("\n=== Board State ===")
    print(f"Player Monsters: {[c.name for c in state.player_monsters]}")
    print(f"Player Spells: {[c.name for c in state.player_spells]}")
    print(f"Opponent Monsters: {[c.name for c in state.opponent_monsters]}")
    print(f"Opponent Spells: {[c.name for c in state.opponent_spells]}")
    print(f"Hand: {[c.name for c in state.hand]}")
