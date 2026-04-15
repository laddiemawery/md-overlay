"""
MD Overlay - Main Entry Point

Yu-Gi-Oh! Master Duel gameplay assistant overlay.
"""

import argparse
import sys
from pathlib import Path

import yaml


def load_config(config_path: str = "config.yaml") -> dict:
    """Load configuration file."""
    config_file = Path(__file__).parent / config_path
    if config_file.exists():
        with open(config_file, "r") as f:
            return yaml.safe_load(f)
    return {}


def cmd_scrape(args, config):
    """Build play pattern database."""
    from scraper.ygoscope_scraper import ManualPlayPatternBuilder

    db_path = config.get("database", {}).get("path", "data/replays.db")

    print("Building play pattern database from known archetype combos...")
    builder = ManualPlayPatternBuilder(db_path=db_path)
    builder.build_patterns()

    # Show some sample suggestions
    print("\n=== Sample Suggestions Test ===")
    test_cases = [
        ("Snake-Eye Ash", ["Original Sinful Spoils - Snake-Eye", "Snake-Eyes Poplar"]),
        ("Tenpai Dragon Paidra", ["Sangen Summoning", "Tenpai Dragon Fadra"]),
        ("Aluber the Jester of Despia", ["Branded Fusion", "Fallen of Albaz"]),
    ]

    for card, hand in test_cases:
        suggestions = builder.get_suggestions(card, hand)
        if suggestions:
            print(f"\n{card} on field, hand: {hand}")
            for s in suggestions[:2]:
                print(f"  -> {s['action'].upper()}: {s['card']}")
                print(f"     {s['reasoning']}")


def cmd_fetch_cards(args, config):
    """Fetch card database."""
    from data.cards.fetch_cards import build_card_database

    output_dir = Path(__file__).parent / "data" / "cards"
    build_card_database(output_dir)
    print("Card database updated successfully!")


def cmd_calibrate(args, config):
    """Run OCR zone calibration."""
    from ocr.card_ocr import MasterDuelOCR

    resolution = tuple(config.get("capture", {}).get("resolution", [1920, 1080]))
    ocr = MasterDuelOCR(resolution=resolution)

    print("Starting zone calibration...")
    print("Make sure Master Duel is visible and in a duel.")
    print("Press any key to capture and display zones...")

    ocr.calibrate_zones()

    if args.save:
        config_path = Path(__file__).parent / "data" / "zone_config.json"
        ocr.save_zone_config(str(config_path))
        print(f"Zone configuration saved to: {config_path}")


def cmd_test_ocr(args, config):
    """Test OCR on current screen."""
    from ocr.card_ocr import MasterDuelOCR
    import time

    resolution = tuple(config.get("capture", {}).get("resolution", [1920, 1080]))
    ocr = MasterDuelOCR(resolution=resolution)

    print("Reading board state in 3 seconds...")
    time.sleep(3)

    state = ocr.read_board_state()

    print("\n=== Detected Board State ===")
    print(f"Player Monsters: {[c.name for c in state.player_monsters]}")
    print(f"Player Spells/Traps: {[c.name for c in state.player_spells]}")
    print(f"Opponent Monsters: {[c.name for c in state.opponent_monsters]}")
    print(f"Opponent Spells/Traps: {[c.name for c in state.opponent_spells]}")
    print(f"Hand: {[c.name for c in state.hand]}")


def cmd_overlay(args, config):
    """Run the overlay."""
    from overlay.overlay_ui import OverlayController
    from ocr.card_ocr import MasterDuelOCR
    from matcher.state_matcher import StateMatcher

    # Load zone config if exists
    zone_config = Path(__file__).parent / "data" / "zone_config.json"

    resolution = tuple(config.get("capture", {}).get("resolution", [1920, 1080]))
    ocr = MasterDuelOCR(resolution=resolution)

    if zone_config.exists():
        ocr.load_zone_config(str(zone_config))

    matcher = StateMatcher(
        db_path=config.get("database", {}).get("path", "data/replays.db")
    )

    auto_scan = config.get("overlay", {}).get("auto_scan", True)
    if args.no_auto_scan:
        auto_scan = False

    print("Starting overlay...")
    print("Hotkeys:")
    print("  Ctrl+Shift+O: Toggle overlay visibility")
    print("  Ctrl+Shift+R: Refresh suggestions")
    print("")

    controller = OverlayController(ocr, matcher)
    controller.start(auto_scan=auto_scan)


def cmd_stats(args, config):
    """Show database statistics."""
    from scraper.duelingbook_scraper import DuelingbookScraper

    scraper = DuelingbookScraper(
        db_path=config.get("database", {}).get("path", "data/replays.db")
    )

    stats = scraper.get_stats()

    print("=== Database Statistics ===")
    print(f"Total Replays: {stats['total_replays']}")
    print(f"Total Actions: {stats['total_actions']}")
    print(f"Unique Cards: {stats['unique_cards']}")

    if stats['top_cards']:
        print("\nTop 20 Most Played Cards:")
        for card, count in stats['top_cards']:
            print(f"  {count:>5}x {card}")


def main():
    parser = argparse.ArgumentParser(
        description="MD Overlay - Yu-Gi-Oh! Master Duel Gameplay Assistant"
    )
    parser.add_argument(
        "--config", "-c",
        default="config.yaml",
        help="Path to config file"
    )

    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Overlay command (default)
    overlay_parser = subparsers.add_parser("overlay", help="Run the overlay")
    overlay_parser.add_argument(
        "--no-auto-scan",
        action="store_true",
        help="Disable automatic board scanning"
    )

    # Scrape command
    scrape_parser = subparsers.add_parser("scrape", help="Scrape Duelingbook replays")
    scrape_parser.add_argument(
        "--archetype", "-a",
        help="Specific archetype to scrape"
    )
    scrape_parser.add_argument(
        "--limit", "-l",
        type=int,
        default=50,
        help="Number of replays per archetype"
    )

    # Fetch cards command
    subparsers.add_parser("fetch-cards", help="Fetch card database from YGOPRODECK")

    # Calibrate command
    calibrate_parser = subparsers.add_parser("calibrate", help="Calibrate OCR zones")
    calibrate_parser.add_argument(
        "--save", "-s",
        action="store_true",
        help="Save calibration to file"
    )

    # Test OCR command
    subparsers.add_parser("test-ocr", help="Test OCR on current screen")

    # Stats command
    subparsers.add_parser("stats", help="Show database statistics")

    args = parser.parse_args()
    config = load_config(args.config)

    if args.command is None or args.command == "overlay":
        cmd_overlay(args, config)
    elif args.command == "scrape":
        cmd_scrape(args, config)
    elif args.command == "fetch-cards":
        cmd_fetch_cards(args, config)
    elif args.command == "calibrate":
        cmd_calibrate(args, config)
    elif args.command == "test-ocr":
        cmd_test_ocr(args, config)
    elif args.command == "stats":
        cmd_stats(args, config)


if __name__ == "__main__":
    main()
