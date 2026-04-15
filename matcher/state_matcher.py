"""
Board State Matcher

Matches the current game state against the play patterns database to
suggest optimal plays based on known archetype combos.
Filters all suggestions through Master Duel banlist.
"""

import sqlite3
import json
import sys
from dataclasses import dataclass
from typing import Optional
from pathlib import Path

from rapidfuzz import fuzz, process

# Import banlist for Master Duel filtering
sys.path.insert(0, str(Path(__file__).parent.parent))
from data.master_duel_banlist import banlist, BanStatus


@dataclass
class MatchResult:
    """Result of matching current state to pattern database."""
    pattern_id: int
    similarity_score: float
    suggested_action: str
    card_to_play: str
    reasoning: str
    archetype: str


@dataclass
class BoardStateQuery:
    """Query representation of board state for matching."""
    player_monsters: list[str]
    player_spells: list[str]
    opponent_monsters: list[str]
    opponent_spells: list[str]
    hand: list[str]
    graveyard: list[str]
    banished: list[str]


class StateMatcher:
    """Matches board states against play patterns database."""

    def __init__(self, db_path: str = "data/replays.db"):
        self.db_path = Path(db_path)
        self._load_patterns()
        self._load_card_names()

    def _load_patterns(self):
        """Load play patterns from database."""
        self.patterns = []
        self.starter_cards = set()

        if not self.db_path.exists():
            return

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                SELECT id, archetype, starter_card, starter_action,
                       follow_up_card, follow_up_action, reasoning, priority
                FROM play_patterns
                ORDER BY priority
            """)

            for row in cursor.fetchall():
                pattern = {
                    "id": row[0],
                    "archetype": row[1],
                    "starter_card": row[2],
                    "starter_action": row[3],
                    "follow_up_card": row[4],
                    "follow_up_action": row[5],
                    "reasoning": row[6],
                    "priority": row[7]
                }
                self.patterns.append(pattern)
                self.starter_cards.add(row[2])

        except sqlite3.OperationalError:
            # Table doesn't exist yet
            pass

        conn.close()

    def _load_card_names(self):
        """Load card names for fuzzy matching."""
        self.card_names = []
        card_db_path = self.db_path.parent / "cards" / "card_names.json"

        if card_db_path.exists():
            with open(card_db_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.card_names = list(data.keys())

    def _fuzzy_match_card(self, ocr_text: str, threshold: int = 70) -> Optional[str]:
        """Match OCR text to known card name."""
        if not self.card_names or not ocr_text:
            return None

        result = process.extractOne(
            ocr_text,
            self.card_names,
            scorer=fuzz.ratio
        )

        if result and result[1] >= threshold:
            return result[0]
        return None

    def _normalize_card_name(self, name: str) -> str:
        """Normalize card name for matching."""
        matched = self._fuzzy_match_card(name)
        return matched if matched else name

    def find_matching_patterns(
        self,
        cards_on_field: list[str],
        cards_in_hand: list[str]
    ) -> list[dict]:
        """Find patterns matching the current board state."""
        matches = []

        # Normalize card names
        field_normalized = [self._normalize_card_name(c) for c in cards_on_field]
        hand_normalized = [self._normalize_card_name(c) for c in cards_in_hand]

        all_available = set(field_normalized + hand_normalized)

        for pattern in self.patterns:
            starter = pattern["starter_card"]
            follow_up = pattern["follow_up_card"]

            # Check if starter card is on field
            starter_on_field = any(
                fuzz.ratio(starter.lower(), card.lower()) > 80
                for card in field_normalized
            )

            if not starter_on_field:
                continue

            # Calculate confidence based on follow-up availability
            follow_up_available = any(
                fuzz.ratio(follow_up.lower(), card.lower()) > 80
                for card in all_available
            )

            confidence = 0.9 if follow_up_available else 0.5

            matches.append({
                "pattern_id": pattern["id"],
                "card": follow_up,
                "action": pattern["follow_up_action"],
                "reasoning": pattern["reasoning"],
                "confidence": confidence,
                "archetype": pattern["archetype"],
                "priority": pattern["priority"],
                "follow_up_in_hand": follow_up_available
            })

        # Sort by confidence and priority
        matches.sort(key=lambda x: (-x["confidence"], x["priority"]))

        return matches

    def suggest_plays(
        self,
        query: BoardStateQuery,
        limit: int = 3
    ) -> list[dict]:
        """Get play suggestions for the current board state."""
        # Combine all cards on player's field
        cards_on_field = query.player_monsters + query.player_spells

        # Get matching patterns
        matches = self.find_matching_patterns(cards_on_field, query.hand)

        # Deduplicate by card+action
        seen = set()
        unique_matches = []
        for match in matches:
            key = (match["card"], match["action"])
            if key not in seen:
                seen.add(key)
                unique_matches.append(match)

        # Format for display and apply banlist
        suggestions = []
        for match in unique_matches:
            card = match["card"]
            status = banlist.get_status(card)

            # Skip forbidden cards entirely
            if status == BanStatus.FORBIDDEN:
                continue

            sugg = {
                "card": card,
                "action": match["action"],
                "reasoning": match["reasoning"],
                "confidence": match["confidence"],
                "win_rate": 0.65 if match["follow_up_in_hand"] else 0.45,
                "archetype": match["archetype"]
            }

            # Add banlist notes for restricted cards
            if status == BanStatus.LIMITED:
                sugg["banlist_note"] = "LIMITED (1 copy)"
            elif status == BanStatus.SEMI_LIMITED:
                sugg["banlist_note"] = "SEMI-LIMITED (2 copies)"

            suggestions.append(sugg)

            if len(suggestions) >= limit:
                break

        return suggestions

    def get_card_statistics(self, card_name: str) -> dict:
        """Get statistics about how a card is typically used."""
        normalized = self._normalize_card_name(card_name)

        # Find all patterns involving this card
        as_starter = [p for p in self.patterns if p["starter_card"] == normalized]
        as_follow_up = [p for p in self.patterns if p["follow_up_card"] == normalized]

        return {
            "card_name": normalized,
            "appears_as_starter": len(as_starter),
            "appears_as_follow_up": len(as_follow_up),
            "common_follow_ups": [p["follow_up_card"] for p in as_starter[:5]],
            "commonly_follows": list(set(p["starter_card"] for p in as_follow_up[:5]))
        }


if __name__ == "__main__":
    matcher = StateMatcher()

    # Example query
    query = BoardStateQuery(
        player_monsters=["Snake-Eye Ash"],
        player_spells=[],
        opponent_monsters=["Tenpai Dragon Paidra"],
        opponent_spells=[],
        hand=["Snake-Eyes Poplar", "Original Sinful Spoils - Snake-Eye"],
        graveyard=[],
        banished=[]
    )

    suggestions = matcher.suggest_plays(query)

    print("=== Suggested Plays ===")
    for i, sugg in enumerate(suggestions, 1):
        print(f"\n{i}. {sugg['action'].upper()}: {sugg['card']}")
        print(f"   Reasoning: {sugg['reasoning']}")
        print(f"   Confidence: {sugg['confidence']:.1%}")
        print(f"   Archetype: {sugg['archetype']}")
