"""
Duelingbook Replay Scraper

Scrapes replay data from duelingbook.com for popular archetypes.
"""

import json
import time
import sqlite3
import re
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, asdict

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from tqdm import tqdm


@dataclass
class ReplayAction:
    """Single action in a replay."""
    turn: int
    player: int
    action_type: str  # summon, set, activate, attack, etc.
    card_name: str
    target: Optional[str] = None
    zone: Optional[str] = None


@dataclass
class ReplayData:
    """Parsed replay data."""
    replay_id: str
    player1_deck: str
    player2_deck: str
    winner: int
    actions: list[ReplayAction]
    date: str


class DuelingbookScraper:
    """Scraper for Duelingbook replays."""

    BASE_URL = "https://www.duelingbook.com"

    # Popular archetypes to scrape
    ARCHETYPES = [
        "Snake-Eye", "Yubel", "Tenpai Dragon", "Branded", "Labrynth",
        "Rescue-ACE", "Purrely", "Kashtira", "Runick", "Spright",
        "Tearlaments", "Marincess", "Floowandereeze", "Swordsoul",
        "Exosister", "Salamangreat", "Sky Striker", "Eldlich",
        "Virtual World", "Drytron", "Tri-Brigade", "Phantom Knights",
        "Dracotail", "Kewl Tune", "K9", "Vanquish Soul"
    ]

    def __init__(self, db_path: str = "data/replays.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.driver = None
        self._init_db()

    def _init_db(self):
        """Initialize SQLite database for storing replays."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS replays (
                replay_id TEXT PRIMARY KEY,
                player1_deck TEXT,
                player2_deck TEXT,
                winner INTEGER,
                date TEXT,
                raw_data TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                replay_id TEXT,
                turn INTEGER,
                player INTEGER,
                action_type TEXT,
                card_name TEXT,
                target TEXT,
                zone TEXT,
                action_order INTEGER,
                FOREIGN KEY (replay_id) REFERENCES replays(replay_id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS board_states (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                replay_id TEXT,
                turn INTEGER,
                player INTEGER,
                phase TEXT,
                monster_zones TEXT,
                spell_trap_zones TEXT,
                graveyard TEXT,
                banished TEXT,
                extra_deck_face_up TEXT,
                FOREIGN KEY (replay_id) REFERENCES replays(replay_id)
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_actions_card ON actions(card_name)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_actions_replay ON actions(replay_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_board_states_replay ON board_states(replay_id)
        """)

        conn.commit()
        conn.close()

    def _setup_driver(self):
        """Setup Selenium WebDriver."""
        if self.driver is not None:
            return

        options = Options()
        options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")

        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=options)

    def _close_driver(self):
        """Close WebDriver."""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def search_replays(self, archetype: str, limit: int = 100) -> list[str]:
        """
        Search for replay IDs featuring a specific archetype.

        Note: Duelingbook doesn't have a direct search API, so we need to
        use their replay browser or search functionality.
        """
        self._setup_driver()
        replay_ids = []

        try:
            # Navigate to replay search
            search_url = f"{self.BASE_URL}/replays"
            self.driver.get(search_url)

            # Wait for page load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )

            # Try to find search input and search for archetype
            try:
                search_input = WebDriverWait(self.driver, 5).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='text'], input.search"))
                )
                search_input.clear()
                search_input.send_keys(archetype)
                time.sleep(2)  # Wait for search results
            except Exception:
                pass  # Search might work differently

            # Extract replay links from the page
            replay_links = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='replay?id=']")

            for link in replay_links[:limit]:
                href = link.get_attribute("href")
                if href:
                    match = re.search(r'replay\?id=(\d+)', href)
                    if match:
                        replay_ids.append(match.group(1))

            # Also try extracting from onclick handlers or data attributes
            elements = self.driver.find_elements(By.CSS_SELECTOR, "[data-replay-id], [onclick*='replay']")
            for elem in elements:
                replay_id = elem.get_attribute("data-replay-id")
                if replay_id:
                    replay_ids.append(replay_id)

                onclick = elem.get_attribute("onclick")
                if onclick:
                    match = re.search(r'(\d{6,})', onclick)
                    if match:
                        replay_ids.append(match.group(1))

        except Exception as e:
            print(f"Error searching replays for {archetype}: {e}")

        return list(set(replay_ids))[:limit]

    def fetch_replay(self, replay_id: str) -> Optional[dict]:
        """Fetch a single replay's data."""
        self._setup_driver()

        try:
            url = f"{self.BASE_URL}/replay?id={replay_id}"
            self.driver.get(url)

            # Wait for replay to load
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "#duel_log, .duel-log, .game-log"))
            )

            # Give extra time for dynamic content
            time.sleep(2)

            # Extract game log
            game_log = self._extract_game_log()

            # Extract deck information if available
            deck_info = self._extract_deck_info()

            return {
                "replay_id": replay_id,
                "game_log": game_log,
                "deck_info": deck_info,
                "url": url
            }

        except Exception as e:
            print(f"Error fetching replay {replay_id}: {e}")
            return None

    def _extract_game_log(self) -> list[dict]:
        """Extract game log entries from the current page."""
        log_entries = []

        # Try various selectors for the game log
        selectors = [
            "#duel_log .log-entry",
            ".duel-log .entry",
            ".game-log div",
            "#log_content div",
            ".log-line"
        ]

        for selector in selectors:
            elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
            if elements:
                for elem in elements:
                    text = elem.text.strip()
                    if text:
                        entry = self._parse_log_entry(text)
                        if entry:
                            log_entries.append(entry)
                break

        # Fallback: get all text from log container
        if not log_entries:
            try:
                log_container = self.driver.find_element(By.CSS_SELECTOR, "#duel_log, .duel-log, .game-log")
                full_text = log_container.text
                for line in full_text.split('\n'):
                    entry = self._parse_log_entry(line.strip())
                    if entry:
                        log_entries.append(entry)
            except Exception:
                pass

        return log_entries

    def _parse_log_entry(self, text: str) -> Optional[dict]:
        """Parse a single log entry into structured data."""
        if not text:
            return None

        entry = {"raw": text}

        # Common patterns in duel logs
        patterns = {
            "summon": r"(?:Normal |Special |Link |Synchro |Xyz |Fusion |Ritual )?Summon[s]?\s+[\"']?(.+?)[\"']?(?:\s|$)",
            "activate": r"activate[s]?\s+(?:the effect of\s+)?[\"']?(.+?)[\"']?(?:\s|$)",
            "set": r"Set[s]?\s+[\"']?(.+?)[\"']?(?:\s|$)",
            "attack": r"[\"']?(.+?)[\"']?\s+attacks?\s+[\"']?(.+?)[\"']?",
            "destroy": r"destroy[s]?\s+[\"']?(.+?)[\"']?",
            "send": r"send[s]?\s+[\"']?(.+?)[\"']?\s+to\s+(?:the\s+)?(\w+)",
            "add": r"add[s]?\s+[\"']?(.+?)[\"']?\s+(?:to|from)",
            "draw": r"draw[s]?\s+(\d+)\s+card",
            "turn": r"Turn\s+(\d+)",
            "phase": r"(Draw|Standby|Main|Battle|End)\s+Phase",
        }

        text_lower = text.lower()

        for action_type, pattern in patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                entry["action_type"] = action_type
                entry["card_name"] = match.group(1) if match.groups() else None
                if len(match.groups()) > 1:
                    entry["target"] = match.group(2)
                break

        # Determine player
        if "player 1" in text_lower or "p1" in text_lower:
            entry["player"] = 1
        elif "player 2" in text_lower or "p2" in text_lower:
            entry["player"] = 2

        return entry

    def _extract_deck_info(self) -> dict:
        """Extract deck archetype information."""
        deck_info = {"player1": "Unknown", "player2": "Unknown"}

        try:
            # Look for deck name elements
            deck_elements = self.driver.find_elements(By.CSS_SELECTOR, ".deck-name, .player-deck, [class*='deck']")
            for i, elem in enumerate(deck_elements[:2]):
                text = elem.text.strip()
                if text:
                    deck_info[f"player{i+1}"] = text
        except Exception:
            pass

        return deck_info

    def parse_replay(self, raw_data: dict) -> Optional[ReplayData]:
        """Parse raw replay data into structured format."""
        if not raw_data or not raw_data.get("game_log"):
            return None

        actions = []
        current_turn = 0
        action_order = 0

        for entry in raw_data["game_log"]:
            if entry.get("action_type") == "turn":
                current_turn = int(entry.get("card_name", 0))
                continue

            if entry.get("action_type") and entry.get("card_name"):
                action = ReplayAction(
                    turn=current_turn,
                    player=entry.get("player", 0),
                    action_type=entry["action_type"],
                    card_name=entry["card_name"],
                    target=entry.get("target"),
                    zone=entry.get("zone")
                )
                actions.append(action)
                action_order += 1

        deck_info = raw_data.get("deck_info", {})

        return ReplayData(
            replay_id=raw_data["replay_id"],
            player1_deck=deck_info.get("player1", "Unknown"),
            player2_deck=deck_info.get("player2", "Unknown"),
            winner=0,  # Would need to parse from log
            actions=actions,
            date=""
        )

    def save_replay(self, replay: ReplayData, raw_data: dict):
        """Save parsed replay to database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # Insert replay
            cursor.execute("""
                INSERT OR REPLACE INTO replays (replay_id, player1_deck, player2_deck, winner, date, raw_data)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                replay.replay_id,
                replay.player1_deck,
                replay.player2_deck,
                replay.winner,
                replay.date,
                json.dumps(raw_data)
            ))

            # Delete old actions for this replay
            cursor.execute("DELETE FROM actions WHERE replay_id = ?", (replay.replay_id,))

            # Insert actions
            for i, action in enumerate(replay.actions):
                cursor.execute("""
                    INSERT INTO actions (replay_id, turn, player, action_type, card_name, target, zone, action_order)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    replay.replay_id,
                    action.turn,
                    action.player,
                    action.action_type,
                    action.card_name,
                    action.target,
                    action.zone,
                    i
                ))

            conn.commit()
        except Exception as e:
            print(f"Error saving replay {replay.replay_id}: {e}")
            conn.rollback()
        finally:
            conn.close()

    def scrape_archetype(self, archetype: str, limit: int = 50):
        """Scrape replays for a specific archetype."""
        print(f"Scraping replays for: {archetype}")

        replay_ids = self.search_replays(archetype, limit)
        print(f"Found {len(replay_ids)} replay IDs")

        for replay_id in tqdm(replay_ids, desc=f"Fetching {archetype}"):
            raw_data = self.fetch_replay(replay_id)
            if raw_data:
                parsed = self.parse_replay(raw_data)
                if parsed:
                    self.save_replay(parsed, raw_data)

            # Rate limiting
            time.sleep(1.5)

    def scrape_all_archetypes(self, limit_per_archetype: int = 50):
        """Scrape replays for all configured archetypes."""
        try:
            for archetype in self.ARCHETYPES:
                self.scrape_archetype(archetype, limit_per_archetype)
                time.sleep(3)  # Pause between archetypes
        finally:
            self._close_driver()

    def get_stats(self) -> dict:
        """Get statistics about scraped data."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM replays")
        total_replays = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM actions")
        total_actions = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT card_name) FROM actions")
        unique_cards = cursor.fetchone()[0]

        cursor.execute("""
            SELECT card_name, COUNT(*) as count
            FROM actions
            GROUP BY card_name
            ORDER BY count DESC
            LIMIT 20
        """)
        top_cards = cursor.fetchall()

        conn.close()

        return {
            "total_replays": total_replays,
            "total_actions": total_actions,
            "unique_cards": unique_cards,
            "top_cards": top_cards
        }


if __name__ == "__main__":
    scraper = DuelingbookScraper()

    # Start with a single archetype for testing
    scraper.scrape_archetype("Snake-Eye", limit=10)

    stats = scraper.get_stats()
    print(f"\nScraping Stats:")
    print(f"  Total Replays: {stats['total_replays']}")
    print(f"  Total Actions: {stats['total_actions']}")
    print(f"  Unique Cards: {stats['unique_cards']}")
