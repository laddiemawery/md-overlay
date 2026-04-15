"""
Decision Tree for Play Sequences

Handles branching logic when plays are negated or interrupted.
Tracks game state and provides alternative lines.
Filters all suggestions through Master Duel banlist.
"""

from dataclasses import dataclass, field
from typing import Optional
from enum import Enum
import sys
from pathlib import Path

# Import banlist for Master Duel filtering
sys.path.insert(0, str(Path(__file__).parent.parent))
from data.master_duel_banlist import banlist, BanStatus


class PlayOutcome(Enum):
    RESOLVED = "resolved"
    NEGATED = "negated"
    NIBIRU = "nibiru"
    ASH = "ash"
    VEILER = "veiler"
    IMPERM = "imperm"
    CALLED_BY = "called_by"
    MAXX_C = "under_maxx_c"
    DESTROYED = "destroyed"


@dataclass
class GameState:
    """Represents the current game state for branching."""
    monsters_on_field: list[str] = field(default_factory=list)
    spells_on_field: list[str] = field(default_factory=list)
    cards_in_hand: list[str] = field(default_factory=list)
    cards_in_gy: list[str] = field(default_factory=list)
    cards_banished: list[str] = field(default_factory=list)
    summon_count: int = 0
    negates_used: list[str] = field(default_factory=list)
    resources_spent: list[str] = field(default_factory=list)


@dataclass
class PlayNode:
    """A node in the decision tree."""
    card: str
    action: str
    reasoning: str
    confidence: float

    # Branches based on outcomes
    on_resolve: Optional['PlayNode'] = None
    on_negate: Optional['PlayNode'] = None
    on_nibiru: Optional['PlayNode'] = None
    on_ash: Optional['PlayNode'] = None
    on_destruction: Optional['PlayNode'] = None

    # Alternative plays at same level
    alternatives: list['PlayNode'] = field(default_factory=list)

    # State after this play resolves
    resulting_state: Optional[GameState] = None


class DecisionTree:
    """
    Manages play sequences with branching logic.
    Tracks combo progressions and recovery options.
    """

    # Combo progressions - what to do AFTER a card resolves
    COMBO_LINES = {
        "Snake-Eye": {
            "Snake-Eye Ash": [
                {"card": "Original Sinful Spoils - Snake-Eye", "action": "activate", "reasoning": "Search Snake-Eyes Flamberge Dragon (searched by Ash)"},
                {"card": "Snake-Eyes Poplar", "action": "summon", "reasoning": "Special summon from hand/deck for link material"},
                {"card": "Snake-Eyes Flamberge Dragon", "action": "summon", "reasoning": "Place in zone for later revival"},
            ],
            "Snake-Eyes Poplar": [
                {"card": "Snake-Eye Ash", "action": "summon", "reasoning": "Summon Ash from deck (Poplar effect)"},
                {"card": "Linkuriboh", "action": "summon", "reasoning": "Link away Poplar for protection"},
                {"card": "I:P Masquerena", "action": "summon", "reasoning": "Link 2 for opponent's turn plays"},
            ],
            "Original Sinful Spoils - Snake-Eye": [
                {"card": "Snake-Eyes Flamberge Dragon", "action": "summon", "reasoning": "Place Flamberge in zone (searched)"},
                {"card": "Snake-Eye Ash", "action": "activate", "reasoning": "Trigger Ash effect if in zone"},
                {"card": "Apollousa, Bow of the Goddess", "action": "summon", "reasoning": "Build towards negation board"},
            ],
            "Snake-Eyes Flamberge Dragon": [
                {"card": "Diabellstar the Black Witch", "action": "summon", "reasoning": "Link climb with Flamberge"},
                {"card": "Snake-Eye Ash", "action": "activate", "reasoning": "Revive Ash with Flamberge GY effect"},
                {"card": "Apollousa, Bow of the Goddess", "action": "summon", "reasoning": "Make Apollousa for negates"},
            ],
        },
        "Tenpai Dragon": {
            "Tenpai Dragon Paidra": [
                {"card": "Tenpai Dragon Fadra", "action": "summon", "reasoning": "Summon Fadra for Synchro plays"},
                {"card": "Sangen Summoning", "action": "activate", "reasoning": "Search another Tenpai or extend"},
                {"card": "Tenpai Dragon Chundra", "action": "summon", "reasoning": "Level 7 Synchro setup"},
            ],
            "Tenpai Dragon Fadra": [
                {"card": "Tenpai Dragon Paidra", "action": "summon", "reasoning": "Summon Paidra from deck"},
                {"card": "Trident Dragion", "action": "summon", "reasoning": "Synchro into Trident for triple attack"},
                {"card": "Bystial Dis Pater", "action": "summon", "reasoning": "Level 10 Synchro option"},
            ],
            "Sangen Summoning": [
                {"card": "Tenpai Dragon Paidra", "action": "summon", "reasoning": "Get Paidra on field"},
                {"card": "Battle Phase", "action": "enter", "reasoning": "Enter BP for Tenpai effects"},
            ],
        },
        "Branded": {
            "Aluber the Jester of Despia": [
                {"card": "Branded Fusion", "action": "activate", "reasoning": "Use searched Branded Fusion"},
                {"card": "Branded Opening", "action": "activate", "reasoning": "Alternative if Fusion not searched"},
                {"card": "Fallen of Albaz", "action": "summon", "reasoning": "Manual fusion option"},
            ],
            "Branded Fusion": [
                {"card": "Lubellion the Searing Dragon", "action": "summon", "reasoning": "Fusion summon Lubellion"},
                {"card": "Albion the Branded Dragon", "action": "summon", "reasoning": "Fusion into Albion for setup"},
                {"card": "Mirrorjade the Iceblade Dragon", "action": "summon", "reasoning": "Lubellion effect into Mirrorjade"},
            ],
            "Lubellion the Searing Dragon": [
                {"card": "Mirrorjade the Iceblade Dragon", "action": "summon", "reasoning": "Fuse into Mirrorjade (boss)"},
                {"card": "Branded in Red", "action": "set", "reasoning": "Set for opponent's turn fusion"},
                {"card": "Albion the Branded Dragon", "action": "activate", "reasoning": "Send Albion, set Branded spell"},
            ],
            "Mirrorjade the Iceblade Dragon": [
                {"card": "Set backrow", "action": "set", "reasoning": "Set Branded in Red or traps"},
                {"card": "Pass turn", "action": "pass", "reasoning": "Mirrorjade + backrow is solid endboard"},
            ],
        },
        "Kashtira": {
            "Kashtira Unicorn": [
                {"card": "Kashtira Birth", "action": "activate", "reasoning": "Search Riseheart or Fenrir"},
                {"card": "Kashtira Fenrir", "action": "summon", "reasoning": "Summon Fenrir for Xyz"},
                {"card": "Kashtira Arise-Heart", "action": "summon", "reasoning": "Xyz into Arise-Heart"},
            ],
            "Kashtira Fenrir": [
                {"card": "Kashtira Unicorn", "action": "summon", "reasoning": "Summon Unicorn from deck"},
                {"card": "Kashtira Shangri-Ira", "action": "summon", "reasoning": "Xyz for zone lock"},
                {"card": "Kashtira Arise-Heart", "action": "summon", "reasoning": "Overlay into Arise-Heart"},
            ],
            "Kashtira Arise-Heart": [
                {"card": "Activate effect", "action": "activate", "reasoning": "Attach opponent's cards as material"},
                {"card": "Set Kashtira traps", "action": "set", "reasoning": "Set Birth or Big Bang for follow-up"},
            ],
        },
        "Sky Striker": {
            "Sky Striker Ace - Raye": [
                {"card": "Sky Striker Mobilize - Engage!", "action": "activate", "reasoning": "Search spell and draw"},
                {"card": "Sky Striker Ace - Kagari", "action": "summon", "reasoning": "Link into Kagari"},
            ],
            "Sky Striker Ace - Kagari": [
                {"card": "Sky Striker Mobilize - Engage!", "action": "activate", "reasoning": "Recover Engage from GY"},
                {"card": "Sky Striker Ace - Shizuku", "action": "summon", "reasoning": "Link into Shizuku for end phase search"},
                {"card": "Sky Striker Ace - Hayate", "action": "summon", "reasoning": "Link into Hayate for GY setup"},
            ],
            "Sky Striker Mobilize - Engage!": [
                {"card": "Sky Striker Mecha - Widow Anchor", "action": "activate", "reasoning": "Searched disruption"},
                {"card": "Sky Striker Ace - Kagari", "action": "summon", "reasoning": "Link summon for recursion"},
                {"card": "Sky Striker Mecha Modules - Multirole", "action": "activate", "reasoning": "Set up end phase value"},
            ],
        },
        "Vanquish Soul": {
            "Vanquish Soul Razen": [
                {"card": "Stake your Soul!", "action": "activate", "reasoning": "Search VS monster"},
                {"card": "Vanquish Soul Dr. Mad Love", "action": "summon", "reasoning": "Summon Mad Love for reveals"},
                {"card": "Vanquish Soul Heavy Borger", "action": "summon", "reasoning": "Extend with Borger"},
            ],
            "Stake your Soul!": [
                {"card": "Vanquish Soul Razen", "action": "summon", "reasoning": "Get Razen on field"},
                {"card": "Vanquish Soul Dr. Mad Love", "action": "summon", "reasoning": "Search Mad Love"},
                {"card": "Rock of the Vanquisher", "action": "set", "reasoning": "Set continuous trap"},
            ],
        },
    }

    # Recovery plays after interruptions
    RECOVERY_PLAYS = {
        "Snake-Eye": {
            "on_ash": [
                {"card": "Snake-Eyes Poplar", "action": "summon", "reasoning": "Extend without searching - Poplar doesn't search on summon"},
                {"card": "Diabellstar the Black Witch", "action": "summon", "reasoning": "Alternative starter that sets Sinful Spoils"},
                {"card": "Snake-Eye Oak", "action": "activate", "reasoning": "Secondary search if available"},
            ],
            "on_nibiru": [
                {"card": "Snake-Eyes Flamberge Dragon", "action": "activate", "reasoning": "Use GY effect to recover"},
                {"card": "Original Sinful Spoils - Snake-Eye", "action": "activate", "reasoning": "Place from GY to continue"},
                {"card": "I:P Masquerena", "action": "summon", "reasoning": "If survived, link on opponent's turn"},
            ],
            "on_negate": [
                {"card": "Snake-Eyes Poplar", "action": "summon", "reasoning": "Use Poplar as follow-up if Ash was negated"},
                {"card": "Called by the Grave", "action": "activate", "reasoning": "Banish their hand trap, replay"},
                {"card": "Crossout Designator", "action": "activate", "reasoning": "Negate their negate, continue"},
            ],
        },
        "Tenpai Dragon": {
            "on_ash": [
                {"card": "Tenpai Dragon Fadra", "action": "summon", "reasoning": "Fadra doesn't search, can still synchro"},
                {"card": "Sangen Kaimen", "action": "activate", "reasoning": "Alternative way to get dragons"},
            ],
            "on_nibiru": [
                {"card": "Tenpai Dragon Genroku", "action": "activate", "reasoning": "Battle phase recovery"},
                {"card": "Sangen Summoning", "action": "activate", "reasoning": "Recover in battle phase"},
            ],
            "on_negate": [
                {"card": "Tenpai Dragon Fadra", "action": "summon", "reasoning": "Continue with Fadra plays"},
            ],
        },
        "Branded": {
            "on_ash": [
                {"card": "Fallen of Albaz", "action": "summon", "reasoning": "Manual fusion without Branded Fusion"},
                {"card": "Branded Opening", "action": "activate", "reasoning": "Alternative search path"},
                {"card": "Aluber the Jester of Despia", "action": "summon", "reasoning": "Search different Branded card"},
            ],
            "on_nibiru": [
                {"card": "Branded in Red", "action": "activate", "reasoning": "Fuse during opponent's turn instead"},
                {"card": "Mirrorjade the Iceblade Dragon", "action": "activate", "reasoning": "If Mirrorjade survived, use banish effect"},
            ],
            "on_negate": [
                {"card": "Branded in Red", "action": "activate", "reasoning": "Respond with quick fusion"},
                {"card": "Albion the Branded Dragon", "action": "activate", "reasoning": "GY effect to set Branded spell"},
            ],
        },
        "Kashtira": {
            "on_ash": [
                {"card": "Kashtira Fenrir", "action": "summon", "reasoning": "Fenrir searches on summon, different timing"},
                {"card": "Pressured Planet Wraitsoth", "action": "activate", "reasoning": "Field spell search"},
            ],
            "on_nibiru": [
                {"card": "Kashtira Arise-Heart", "action": "activate", "reasoning": "If Arise-Heart survived, continue banishing"},
                {"card": "Kashtira Birth", "action": "activate", "reasoning": "Recover with Birth summons"},
            ],
            "on_negate": [
                {"card": "Kashtira Unicorn", "action": "summon", "reasoning": "Unicorn as backup searcher"},
            ],
        },
        "Sky Striker": {
            "on_ash": [
                {"card": "Sky Striker Ace - Kagari", "action": "summon", "reasoning": "Kagari recovers spells from GY"},
                {"card": "Sky Striker Mecha - Hornet Drones", "action": "activate", "reasoning": "Token for link without searching"},
            ],
            "on_nibiru": [
                {"card": "Sky Striker Ace - Raye", "action": "activate", "reasoning": "Raye GY effect to resummon"},
                {"card": "Sky Striker Mobilize - Engage!", "action": "activate", "reasoning": "Search and rebuild"},
            ],
            "on_negate": [
                {"card": "Sky Striker Ace - Shizuku", "action": "summon", "reasoning": "End phase search to recover"},
                {"card": "Sky Striker Mecha - Widow Anchor", "action": "activate", "reasoning": "Use different spell"},
            ],
        },
        "Vanquish Soul": {
            "on_ash": [
                {"card": "Vanquish Soul Dr. Mad Love", "action": "summon", "reasoning": "Mad Love reveals don't search"},
                {"card": "Vanquish Soul Heavy Borger", "action": "summon", "reasoning": "Borger for different plays"},
            ],
            "on_nibiru": [
                {"card": "Stake your Soul!", "action": "activate", "reasoning": "Recover with trap effect"},
                {"card": "Vanquish Soul Razen", "action": "activate", "reasoning": "Hand effect if survived"},
            ],
            "on_negate": [
                {"card": "Rock of the Vanquisher", "action": "activate", "reasoning": "Secondary reveal effects"},
            ],
        },
        # Generic recovery options
        "Generic": {
            "on_ash": [
                {"card": "Called by the Grave", "action": "activate", "reasoning": "Banish Ash from GY to negate"},
                {"card": "Crossout Designator", "action": "activate", "reasoning": "Negate Ash if you run it"},
            ],
            "on_nibiru": [
                {"card": "Effect Veiler", "action": "activate", "reasoning": "Negate Nibiru token if relevant"},
                {"card": "Infinite Impermanence", "action": "activate", "reasoning": "Negate threats"},
                {"card": "Pass turn", "action": "pass", "reasoning": "Set backrow and pass if board is gone"},
            ],
            "on_veiler": [
                {"card": "Called by the Grave", "action": "activate", "reasoning": "Chain Called By to negate Veiler"},
            ],
            "on_imperm": [
                {"card": "Move to different column", "action": "summon", "reasoning": "New summons avoid Imperm column"},
            ],
            "on_maxx_c": [
                {"card": "Called by the Grave", "action": "activate", "reasoning": "Banish Maxx C before summoning"},
                {"card": "Crossout Designator", "action": "activate", "reasoning": "Negate Maxx C"},
                {"card": "Single negate endboard", "action": "pass", "reasoning": "Make 1 negate and pass to avoid giving cards"},
                {"card": "Full combo anyway", "action": "continue", "reasoning": "If hand is strong enough, push through"},
            ],
        },
    }

    def __init__(self):
        self.current_state = GameState()
        self.history: list[tuple[str, PlayOutcome]] = []
        self.current_archetype: Optional[str] = None
        self.forced_archetype: Optional[str] = None  # User-selected archetype
        self.banlist = banlist  # Master Duel banlist

    def _apply_banlist_filter(self, plays: list[dict]) -> list[dict]:
        """
        Filter plays through Master Duel banlist.
        Removes forbidden cards, adds warnings for limited/semi-limited.
        """
        filtered = []
        for play in plays:
            card = play.get("card", "")
            status = self.banlist.get_status(card)

            # Skip forbidden cards entirely
            if status == BanStatus.FORBIDDEN:
                continue

            play_copy = play.copy()

            # Add banlist notes for restricted cards
            if status == BanStatus.LIMITED:
                play_copy["banlist_note"] = "LIMITED (1 copy)"
            elif status == BanStatus.SEMI_LIMITED:
                play_copy["banlist_note"] = "SEMI-LIMITED (2 copies)"

            filtered.append(play_copy)

        return filtered

    def set_archetype(self, archetype: str):
        """Set the archetype manually (from user selection)."""
        if archetype == "auto" or archetype is None:
            self.forced_archetype = None
        else:
            self.forced_archetype = archetype

    def get_combo_continuation(
        self,
        resolved_card: str,
        available_cards: list[str]
    ) -> list[dict]:
        """Get the next plays after a card resolves successfully."""

        # Detect archetype
        archetype = self.detect_archetype(available_cards + [resolved_card])

        combo_plays = []

        # Find matching card in combo lines
        if archetype in self.COMBO_LINES:
            archetype_combos = self.COMBO_LINES[archetype]

            # Check for exact match or partial match
            for card_name, plays in archetype_combos.items():
                if card_name.lower() in resolved_card.lower() or resolved_card.lower() in card_name.lower():
                    for play in plays:
                        # Check availability
                        card_available = any(
                            play["card"].lower() in c.lower() or c.lower() in play["card"].lower()
                            for c in available_cards
                        )

                        combo_plays.append({
                            **play,
                            "available": card_available,
                            "confidence": 0.9 if card_available else 0.5,
                            "archetype": archetype,
                            "is_combo_step": True,
                        })
                    break

        # If no specific combo found, return generic follow-ups
        if not combo_plays:
            combo_plays = [
                {"card": "Continue combo", "action": "activate", "reasoning": "Use next effect in hand",
                 "available": True, "confidence": 0.7, "archetype": "Generic"},
                {"card": "Build board", "action": "summon", "reasoning": "Summon additional monsters",
                 "available": True, "confidence": 0.6, "archetype": "Generic"},
            ]

        # Sort by confidence
        combo_plays.sort(key=lambda x: -x["confidence"])

        # Apply Master Duel banlist filter
        combo_plays = self._apply_banlist_filter(combo_plays)

        # Record progression
        self.history.append((resolved_card, PlayOutcome.RESOLVED))

        return combo_plays

    def detect_archetype(self, cards: list[str]) -> str:
        """Detect which archetype is being played based on cards."""
        # If user selected an archetype, use that
        if self.forced_archetype:
            return self.forced_archetype

        archetype_signatures = {
            "Snake-Eye": ["Snake-Eye", "Snake-Eyes", "Sinful Spoils"],
            "Tenpai Dragon": ["Tenpai", "Sangen"],
            "Branded": ["Branded", "Albaz", "Despia", "Aluber"],
            "Kashtira": ["Kashtira"],
            "Sky Striker": ["Sky Striker"],
            "Vanquish Soul": ["Vanquish Soul"],
            "Yubel": ["Yubel", "Nightmare"],
            "Labrynth": ["Labrynth"],
        }

        for archetype, signatures in archetype_signatures.items():
            for card in cards:
                for sig in signatures:
                    if sig.lower() in card.lower():
                        return archetype

        return "Generic"

    def get_recovery_plays(
        self,
        negated_card: str,
        outcome: PlayOutcome,
        available_cards: list[str]
    ) -> list[dict]:
        """Get recovery plays after an interruption."""

        # Detect archetype from available cards
        archetype = self.detect_archetype(available_cards + [negated_card])

        # Map outcome to key
        outcome_key = {
            PlayOutcome.NEGATED: "on_negate",
            PlayOutcome.ASH: "on_ash",
            PlayOutcome.NIBIRU: "on_nibiru",
            PlayOutcome.VEILER: "on_negate",
            PlayOutcome.IMPERM: "on_negate",
            PlayOutcome.CALLED_BY: "on_negate",
            PlayOutcome.DESTROYED: "on_negate",
            PlayOutcome.MAXX_C: "on_maxx_c",
        }.get(outcome, "on_negate")

        recovery_plays = []

        # Get archetype-specific recovery
        if archetype in self.RECOVERY_PLAYS:
            archetype_recovery = self.RECOVERY_PLAYS[archetype].get(outcome_key, [])
            for play in archetype_recovery:
                # Check if the card is available
                card_available = any(
                    play["card"].lower() in c.lower()
                    for c in available_cards
                )
                recovery_plays.append({
                    **play,
                    "available": card_available,
                    "confidence": 0.85 if card_available else 0.4,
                    "archetype": archetype,
                })

        # Add generic recovery options
        generic_recovery = self.RECOVERY_PLAYS["Generic"].get(outcome_key, [])
        for play in generic_recovery:
            card_available = any(
                play["card"].lower() in c.lower()
                for c in available_cards
            )
            # Don't duplicate
            if not any(p["card"] == play["card"] for p in recovery_plays):
                recovery_plays.append({
                    **play,
                    "available": card_available,
                    "confidence": 0.7 if card_available else 0.3,
                    "archetype": "Generic",
                })

        # Sort by confidence (available cards first)
        recovery_plays.sort(key=lambda x: -x["confidence"])

        # Apply Master Duel banlist filter
        recovery_plays = self._apply_banlist_filter(recovery_plays)

        # Record in history
        self.history.append((negated_card, outcome))

        return recovery_plays

    def get_nibiru_recovery(self, cards_in_gy: list[str], cards_in_hand: list[str]) -> list[dict]:
        """Specific recovery options after Nibiru resolves."""
        return self.get_recovery_plays(
            "Board",
            PlayOutcome.NIBIRU,
            cards_in_gy + cards_in_hand
        )

    def get_post_maxx_c_line(self, cards_in_hand: list[str]) -> list[dict]:
        """Get optimal line when playing under Maxx C."""
        return self.get_recovery_plays(
            "Combo",
            PlayOutcome.MAXX_C,
            cards_in_hand
        )

    def reset(self):
        """Reset the decision tree state."""
        self.current_state = GameState()
        self.history = []
        self.current_archetype = None


# Singleton instance
decision_tree = DecisionTree()
