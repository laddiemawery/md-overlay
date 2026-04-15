"""
YGOscope Data Scraper

YGOscope has parsed millions of Duelingbook replays.
This scraper fetches processed data from YGOscope.
"""

import json
import sqlite3
import time
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm


@dataclass
class CardStats:
    """Statistics for a card from YGOscope."""
    card_name: str
    play_rate: float
    win_rate: float
    common_combos: list[str]
    common_targets: list[str]


class YGOscopeScraper:
    """Scraper for YGOscope card and replay data."""

    BASE_URL = "https://www.ygoscope.com"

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
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        self._init_db()

    def _init_db(self):
        """Initialize SQLite database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS card_stats (
                card_name TEXT PRIMARY KEY,
                play_rate REAL,
                win_rate REAL,
                common_combos TEXT,
                common_targets TEXT,
                updated_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS play_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                archetype TEXT,
                card_name TEXT,
                action_type TEXT,
                follow_up_card TEXT,
                follow_up_action TEXT,
                frequency INTEGER,
                win_rate REAL
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_patterns_archetype ON play_patterns(archetype)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_patterns_card ON play_patterns(card_name)
        """)

        conn.commit()
        conn.close()

    def fetch_card_stats(self, card_name: str) -> Optional[dict]:
        """Fetch statistics for a specific card."""
        try:
            # YGOscope card search
            search_url = f"{self.BASE_URL}/search"
            params = {"q": card_name}

            response = self.session.get(search_url, params=params, timeout=30)

            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, 'lxml')

            # Extract card stats from page
            stats = {
                "card_name": card_name,
                "play_rate": 0.0,
                "win_rate": 0.0,
                "common_combos": [],
                "common_targets": []
            }

            # Look for stats in the page
            stat_elements = soup.select(".card-stat, .stat-value, [data-stat]")
            for elem in stat_elements:
                text = elem.get_text(strip=True).lower()
                if "play" in text and "%" in text:
                    try:
                        stats["play_rate"] = float(text.replace("%", "").split()[-1]) / 100
                    except (ValueError, IndexError):
                        pass
                elif "win" in text and "%" in text:
                    try:
                        stats["win_rate"] = float(text.replace("%", "").split()[-1]) / 100
                    except (ValueError, IndexError):
                        pass

            return stats

        except Exception as e:
            print(f"Error fetching stats for {card_name}: {e}")
            return None

    def fetch_archetype_data(self, archetype: str) -> list[dict]:
        """Fetch all card data for an archetype."""
        cards_data = []

        try:
            # Search for archetype on YGOscope
            search_url = f"{self.BASE_URL}/search"
            params = {"q": archetype}

            response = self.session.get(search_url, params=params, timeout=30)

            if response.status_code != 200:
                return cards_data

            soup = BeautifulSoup(response.text, 'lxml')

            # Extract card links
            card_links = soup.select("a[href*='/card/'], .card-name, .card-link")

            for link in card_links:
                card_name = link.get_text(strip=True)
                if card_name and archetype.lower() in card_name.lower():
                    stats = self.fetch_card_stats(card_name)
                    if stats:
                        cards_data.append(stats)
                    time.sleep(0.5)  # Rate limiting

        except Exception as e:
            print(f"Error fetching archetype {archetype}: {e}")

        return cards_data

    def save_card_stats(self, stats: dict):
        """Save card statistics to database."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO card_stats
            (card_name, play_rate, win_rate, common_combos, common_targets, updated_at)
            VALUES (?, ?, ?, ?, ?, datetime('now'))
        """, (
            stats["card_name"],
            stats.get("play_rate", 0.0),
            stats.get("win_rate", 0.0),
            json.dumps(stats.get("common_combos", [])),
            json.dumps(stats.get("common_targets", []))
        ))

        conn.commit()
        conn.close()

    def scrape_archetype(self, archetype: str):
        """Scrape all data for an archetype."""
        print(f"Scraping YGOscope for: {archetype}")

        cards_data = self.fetch_archetype_data(archetype)
        print(f"  Found {len(cards_data)} cards")

        for stats in cards_data:
            self.save_card_stats(stats)

    def scrape_all_archetypes(self):
        """Scrape data for all configured archetypes."""
        for archetype in tqdm(self.ARCHETYPES, desc="Scraping archetypes"):
            self.scrape_archetype(archetype)
            time.sleep(2)

    def get_stats(self) -> dict:
        """Get database statistics."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM card_stats")
        total_cards = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM play_patterns")
        total_patterns = cursor.fetchone()[0]

        cursor.execute("""
            SELECT card_name, win_rate FROM card_stats
            ORDER BY win_rate DESC LIMIT 10
        """)
        top_win_rate = cursor.fetchall()

        conn.close()

        return {
            "total_cards": total_cards,
            "total_patterns": total_patterns,
            "top_win_rate": top_win_rate
        }


class ManualPlayPatternBuilder:
    """
    Build play patterns from known archetype combos.

    Since web scraping is unreliable, this builds a knowledge base
    from known optimal plays for popular archetypes.
    """

    PATTERNS = {
        "Snake-Eye": [
            {
                "starter": "Snake-Eye Ash",
                "action": "activate",
                "follow_ups": [
                    ("Original Sinful Spoils - Snake-Eye", "activate", "Search for Snake-Eyes Flamberge Dragon"),
                    ("Snake-Eyes Poplar", "summon", "Special summon for link plays"),
                    ("Snake-Eyes Flamberge Dragon", "summon", "Setup for end board"),
                ]
            },
            {
                "starter": "Snake-Eyes Poplar",
                "action": "summon",
                "follow_ups": [
                    ("Snake-Eye Ash", "summon", "Extend combo"),
                    ("Linkuriboh", "summon", "Link into for protection"),
                ]
            },
            {
                "starter": "Original Sinful Spoils - Snake-Eye",
                "action": "activate",
                "follow_ups": [
                    ("Snake-Eye Ash", "activate", "Search and trigger"),
                    ("Snake-Eyes Flamberge Dragon", "summon", "Go into boss monster"),
                ]
            },
        ],
        "Tenpai Dragon": [
            {
                "starter": "Tenpai Dragon Paidra",
                "action": "summon",
                "follow_ups": [
                    ("Tenpai Dragon Fadra", "summon", "Synchro setup"),
                    ("Sangen Summoning", "activate", "Extend plays"),
                ]
            },
            {
                "starter": "Sangen Summoning",
                "action": "activate",
                "follow_ups": [
                    ("Tenpai Dragon Paidra", "summon", "Get Paidra on board"),
                    ("Tenpai Dragon Fadra", "summon", "Setup synchro"),
                ]
            },
        ],
        "Yubel": [
            {
                "starter": "Spirit of Yubel",
                "action": "summon",
                "follow_ups": [
                    ("Yubel", "summon", "Progress Yubel chain"),
                    ("Nightmare Pain", "activate", "Search or protect"),
                ]
            },
            {
                "starter": "Nightmare Pain",
                "action": "activate",
                "follow_ups": [
                    ("Spirit of Yubel", "summon", "Start Yubel chain"),
                    ("Yubel - Terror Incarnate", "summon", "Upgrade Yubel"),
                ]
            },
        ],
        "Branded": [
            {
                "starter": "Branded Fusion",
                "action": "activate",
                "follow_ups": [
                    ("Lubellion the Searing Dragon", "summon", "Fusion summon"),
                    ("Albion the Branded Dragon", "summon", "Set Branded spell/trap"),
                ]
            },
            {
                "starter": "Aluber the Jester of Despia",
                "action": "summon",
                "follow_ups": [
                    ("Branded Fusion", "activate", "Search and use"),
                    ("Branded Opening", "activate", "Alternative search"),
                ]
            },
        ],
        "Vanquish Soul": [
            {
                "starter": "Vanquish Soul Razen",
                "action": "summon",
                "follow_ups": [
                    ("Vanquish Soul Dr. Mad Love", "summon", "Setup reveal plays"),
                    ("Stake your Soul!", "activate", "Search combo piece"),
                ]
            },
            {
                "starter": "Stake your Soul!",
                "action": "activate",
                "follow_ups": [
                    ("Vanquish Soul Razen", "summon", "Get main starter"),
                    ("Vanquish Soul Heavy Borger", "summon", "Extend"),
                ]
            },
        ],
        "Labrynth": [
            {
                "starter": "Lady Labrynth of the Silver Castle",
                "action": "summon",
                "follow_ups": [
                    ("Welcome Labrynth", "activate", "Set trap from deck"),
                    ("Big Welcome Labrynth", "activate", "Special summon"),
                ]
            },
            {
                "starter": "Welcome Labrynth",
                "action": "activate",
                "follow_ups": [
                    ("Lady Labrynth of the Silver Castle", "summon", "Get boss on board"),
                    ("Labrynth Chandraglier", "summon", "Extend plays"),
                ]
            },
        ],
        "K9": [
            {
                "starter": "K9 Kerberos",
                "action": "summon",
                "follow_ups": [
                    ("K9 Laelaps", "summon", "Extend into link plays"),
                    ("K9 Doberman", "summon", "Search K9 spell/trap"),
                ]
            },
            {
                "starter": "K9 Doberman",
                "action": "summon",
                "follow_ups": [
                    ("K9 Kerberos", "summon", "Continue combo"),
                    ("K9 Fenrir", "summon", "Setup negation"),
                ]
            },
        ],
        "Kewl Tune": [
            {
                "starter": "Kewl Riff",
                "action": "activate",
                "follow_ups": [
                    ("Kewl Tune Dragon", "summon", "Synchro summon boss"),
                    ("Kewl Jam", "summon", "Extend plays"),
                ]
            },
            {
                "starter": "Kewl Jam",
                "action": "summon",
                "follow_ups": [
                    ("Kewl Tune Dragon", "summon", "Go into synchro"),
                    ("Kewl Beat", "activate", "Search combo piece"),
                ]
            },
        ],
        "Dracotail": [
            {
                "starter": "Dracotail Sage",
                "action": "summon",
                "follow_ups": [
                    ("Dracotail", "summon", "Special summon from deck"),
                    ("Dracotail Burst", "activate", "Pop and extend"),
                ]
            },
            {
                "starter": "Dracotail",
                "action": "summon",
                "follow_ups": [
                    ("Dracotail Sage", "summon", "Continue combo"),
                    ("Dracotail Dragon", "summon", "Synchro into boss"),
                ]
            },
        ],
        "Kashtira": [
            {
                "starter": "Kashtira Unicorn",
                "action": "summon",
                "follow_ups": [
                    ("Kashtira Birth", "activate", "Search Kashtira monster"),
                    ("Kashtira Fenrir", "summon", "Extend for Xyz"),
                ]
            },
            {
                "starter": "Kashtira Fenrir",
                "action": "summon",
                "follow_ups": [
                    ("Kashtira Unicorn", "summon", "Overlay for Arise-Heart"),
                    ("Kashtiratheosis", "activate", "Search and extend"),
                ]
            },
            {
                "starter": "Kashtira Riseheart",
                "action": "summon",
                "follow_ups": [
                    ("Kashtira Shangri-Ira", "summon", "Xyz summon for lock"),
                    ("Kashtira Arise-Heart", "summon", "Overlay for boss"),
                ]
            },
        ],
        "Spright": [
            {
                "starter": "Spright Blue",
                "action": "summon",
                "follow_ups": [
                    ("Spright Jet", "summon", "Search Spright card"),
                    ("Spright Starter", "activate", "Extend combo"),
                ]
            },
            {
                "starter": "Spright Jet",
                "action": "summon",
                "follow_ups": [
                    ("Spright Blue", "summon", "Extend for Xyz"),
                    ("Gigantic Spright", "summon", "Xyz for search"),
                ]
            },
        ],
        "Sky Striker": [
            {
                "starter": "Sky Striker Ace - Raye",
                "action": "summon",
                "follow_ups": [
                    ("Sky Striker Mobilize - Engage!", "activate", "Search spell and draw"),
                    ("Sky Striker Ace - Kagari", "summon", "Link and recover spell"),
                ]
            },
            {
                "starter": "Sky Striker Ace - Kagari",
                "action": "summon",
                "follow_ups": [
                    ("Sky Striker Mobilize - Engage!", "activate", "Recover and search"),
                    ("Sky Striker Ace - Shizuku", "summon", "End phase search"),
                ]
            },
            {
                "starter": "Sky Striker Mobilize - Engage!",
                "action": "activate",
                "follow_ups": [
                    ("Sky Striker Mecha - Widow Anchor", "activate", "Negate or steal"),
                    ("Sky Striker Ace - Kagari", "summon", "Link to recover"),
                ]
            },
        ],
        "Tearlaments": [
            {
                "starter": "Tearlaments Scheiren",
                "action": "summon",
                "follow_ups": [
                    ("Tearlaments Kitkallos", "summon", "Fusion summon for mill"),
                    ("Tearlaments Reinoheart", "summon", "Send to GY for fusion"),
                ]
            },
            {
                "starter": "Tearlaments Kitkallos",
                "action": "summon",
                "follow_ups": [
                    ("Tearlaments Rulkallos", "summon", "Fusion for negation"),
                    ("Primeval Planet Perlereino", "activate", "Field spell for protection"),
                ]
            },
        ],
        "Rescue-ACE": [
            {
                "starter": "RESCUE-ACE Turbulence",
                "action": "summon",
                "follow_ups": [
                    ("RESCUE-ACE Impulse", "activate", "Set from deck"),
                    ("RESCUE-ACE Hydrant", "summon", "Setup quick effects"),
                ]
            },
            {
                "starter": "RESCUE-ACE Hydrant",
                "action": "summon",
                "follow_ups": [
                    ("RESCUE-ACE Turbulence", "summon", "Get boss on board"),
                    ("ALERT!", "activate", "Search ACE card"),
                ]
            },
        ],
        "Marincess": [
            {
                "starter": "Marincess Blue Tang",
                "action": "summon",
                "follow_ups": [
                    ("Marincess Sea Horse", "summon", "Extend combo"),
                    ("Marincess Coral Anemone", "summon", "Link summon"),
                ]
            },
            {
                "starter": "Marincess Coral Anemone",
                "action": "summon",
                "follow_ups": [
                    ("Marincess Aqua Argonaut", "summon", "Link into boss"),
                    ("Marincess Battle Ocean", "activate", "Equip for protection"),
                ]
            },
        ],
    }

    def __init__(self, db_path: str = "data/replays.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize database tables."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS play_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                archetype TEXT,
                starter_card TEXT,
                starter_action TEXT,
                follow_up_card TEXT,
                follow_up_action TEXT,
                reasoning TEXT,
                priority INTEGER DEFAULT 1
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_patterns_starter ON play_patterns(starter_card)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_patterns_archetype ON play_patterns(archetype)
        """)

        conn.commit()
        conn.close()

    def build_patterns(self):
        """Build play patterns from known data."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Clear existing patterns
        cursor.execute("DELETE FROM play_patterns")

        total_patterns = 0

        for archetype, combos in self.PATTERNS.items():
            for combo in combos:
                starter = combo["starter"]
                starter_action = combo["action"]

                for i, (follow_card, follow_action, reasoning) in enumerate(combo["follow_ups"]):
                    cursor.execute("""
                        INSERT INTO play_patterns
                        (archetype, starter_card, starter_action, follow_up_card, follow_up_action, reasoning, priority)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        archetype,
                        starter,
                        starter_action,
                        follow_card,
                        follow_action,
                        reasoning,
                        i + 1
                    ))
                    total_patterns += 1

        conn.commit()
        conn.close()

        print(f"Built {total_patterns} play patterns for {len(self.PATTERNS)} archetypes")

    def get_suggestions(self, card_on_field: str, cards_in_hand: list[str]) -> list[dict]:
        """Get play suggestions based on current state."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        suggestions = []

        # Look for patterns starting with card on field
        cursor.execute("""
            SELECT follow_up_card, follow_up_action, reasoning, priority, archetype
            FROM play_patterns
            WHERE starter_card = ?
            ORDER BY priority
        """, (card_on_field,))

        for row in cursor.fetchall():
            follow_card, follow_action, reasoning, priority, archetype = row
            # Check if follow-up is in hand or on field
            confidence = 0.8 if follow_card in cards_in_hand else 0.5
            suggestions.append({
                "card": follow_card,
                "action": follow_action,
                "reasoning": reasoning,
                "confidence": confidence,
                "archetype": archetype,
                "priority": priority
            })

        conn.close()

        return suggestions


if __name__ == "__main__":
    # Build manual patterns (more reliable than web scraping)
    builder = ManualPlayPatternBuilder()
    builder.build_patterns()

    # Test suggestions
    suggestions = builder.get_suggestions(
        "Snake-Eye Ash",
        ["Original Sinful Spoils - Snake-Eye", "Snake-Eyes Poplar"]
    )

    print("\n=== Suggestions for Snake-Eye Ash on field ===")
    for sugg in suggestions:
        print(f"  {sugg['action'].upper()}: {sugg['card']}")
        print(f"    Reason: {sugg['reasoning']}")
        print(f"    Confidence: {sugg['confidence']:.0%}")
