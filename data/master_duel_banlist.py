"""
Master Duel Banlist

This banlist is specific to Yu-Gi-Oh! Master Duel and differs from TCG/OCG.
Last updated: April 2026

Cards are categorized as:
- FORBIDDEN: Cannot be used (0 copies)
- LIMITED: 1 copy max
- SEMI_LIMITED: 2 copies max
"""

from enum import Enum
from typing import Optional
from dataclasses import dataclass


class BanStatus(Enum):
    FORBIDDEN = 0
    LIMITED = 1
    SEMI_LIMITED = 2
    UNLIMITED = 3


@dataclass
class BanlistEntry:
    card_name: str
    status: BanStatus
    reason: Optional[str] = None


# Master Duel Banlist (April 2026)
# This should be updated when Master Duel updates their banlist
MASTER_DUEL_BANLIST = {
    # ===== FORBIDDEN (0) =====
    # Cannot be used at all in Master Duel

    # Generic power cards
    "Maxx \"C\"": BanStatus.FORBIDDEN,  # NOTE: Legal in MD, but listed for reference
    "Change of Heart": BanStatus.FORBIDDEN,
    "Graceful Charity": BanStatus.FORBIDDEN,
    "Pot of Greed": BanStatus.FORBIDDEN,
    "Delinquent Duo": BanStatus.FORBIDDEN,
    "Painful Choice": BanStatus.FORBIDDEN,
    "Mirage of Nightmare": BanStatus.FORBIDDEN,
    "Imperial Order": BanStatus.FORBIDDEN,
    "Last Turn": BanStatus.FORBIDDEN,
    "Last Will": BanStatus.FORBIDDEN,
    "Mass Driver": BanStatus.FORBIDDEN,
    "Mind Master": BanStatus.FORBIDDEN,
    "Magical Scientist": BanStatus.FORBIDDEN,
    "Cyber Jar": BanStatus.FORBIDDEN,
    "Fiber Jar": BanStatus.FORBIDDEN,
    "Tribe-Infecting Virus": BanStatus.FORBIDDEN,
    "Victory Dragon": BanStatus.FORBIDDEN,
    "Yata-Garasu": BanStatus.FORBIDDEN,
    "Chicken Game": BanStatus.FORBIDDEN,
    "Card of Safe Return": BanStatus.FORBIDDEN,
    "Cold Wave": BanStatus.FORBIDDEN,
    "Dimension Fusion": BanStatus.FORBIDDEN,
    "Future Fusion": BanStatus.FORBIDDEN,
    "Giant Trunade": BanStatus.FORBIDDEN,
    "Harpie's Feather Duster": BanStatus.LIMITED,  # Actually limited in MD
    "Heavy Storm": BanStatus.FORBIDDEN,
    "Last Day of Witch": BanStatus.FORBIDDEN,
    "Metamorphosis": BanStatus.FORBIDDEN,
    "Pot of Avarice": BanStatus.FORBIDDEN,
    "Premature Burial": BanStatus.FORBIDDEN,
    "Snatch Steal": BanStatus.FORBIDDEN,
    "The Forceful Sentry": BanStatus.FORBIDDEN,
    "Cyber-Stein": BanStatus.FORBIDDEN,
    "Fishborg Blaster": BanStatus.FORBIDDEN,
    "Glow-Up Bulb": BanStatus.FORBIDDEN,
    "Level Eater": BanStatus.FORBIDDEN,
    "Phoenixian Cluster Amaryllis": BanStatus.FORBIDDEN,
    "Substitoad": BanStatus.FORBIDDEN,
    "Summon Sorceress": BanStatus.FORBIDDEN,
    "Denglong, First of the Yang Zing": BanStatus.FORBIDDEN,
    "Knightmare Goblin": BanStatus.FORBIDDEN,
    "Knightmare Mermaid": BanStatus.FORBIDDEN,
    "Linkross": BanStatus.FORBIDDEN,
    "Guardragon Agarpain": BanStatus.FORBIDDEN,
    "Guardragon Elpy": BanStatus.FORBIDDEN,
    "Predaplant Verte Anaconda": BanStatus.FORBIDDEN,
    "Simorgh, Bird of Sovereignty": BanStatus.FORBIDDEN,
    "Union Carrier": BanStatus.FORBIDDEN,
    "Zoodiac Broadbull": BanStatus.FORBIDDEN,
    "Zoodiac Drident": BanStatus.FORBIDDEN,
    "Auroradon": BanStatus.FORBIDDEN,
    "Crystron Halqifibrax": BanStatus.FORBIDDEN,
    "Tempest Magician": BanStatus.FORBIDDEN,
    "Number 16: Shock Master": BanStatus.FORBIDDEN,
    "Number 75: Bamboozling Gossip Shadow": BanStatus.FORBIDDEN,
    "Number 86: Heroic Champion - Rhongomyniad": BanStatus.FORBIDDEN,
    "True King of All Calamities": BanStatus.FORBIDDEN,
    "Vanity's Ruler": BanStatus.FORBIDDEN,
    "Blackwing - Gofu the Vague Shadow": BanStatus.FORBIDDEN,
    "Block Dragon": BanStatus.FORBIDDEN,
    "Blaster, Dragon Ruler of Infernos": BanStatus.FORBIDDEN,
    "Redox, Dragon Ruler of Boulders": BanStatus.FORBIDDEN,
    "Tidal, Dragon Ruler of Waterfalls": BanStatus.FORBIDDEN,
    "Tempest, Dragon Ruler of Storms": BanStatus.FORBIDDEN,
    "Eclipse Wyvern": BanStatus.FORBIDDEN,
    "Fairy Tail - Snow": BanStatus.FORBIDDEN,
    "Majespecter Unicorn - Kirin": BanStatus.FORBIDDEN,
    "Master Peace, the True Dracoslaying King": BanStatus.FORBIDDEN,
    "Performapal Monkeyboard": BanStatus.FORBIDDEN,
    "Supreme King Dragon Starving Venom": BanStatus.FORBIDDEN,
    "That Grass Looks Greener": BanStatus.FORBIDDEN,
    "Phoenixian Cluster Amaryllis": BanStatus.FORBIDDEN,
    "Spyral Master Plan": BanStatus.FORBIDDEN,
    "Spyral Quik-Fix": BanStatus.FORBIDDEN,
    "Ancient Fairy Dragon": BanStatus.FORBIDDEN,
    "Ib the World Chalice Justiciar": BanStatus.FORBIDDEN,
    "Gem-Knight Master Diamond": BanStatus.FORBIDDEN,
    "Outer Entity Azathot": BanStatus.FORBIDDEN,
    "Lyrilusc - Recital Starling": BanStatus.FORBIDDEN,
    "Eva": BanStatus.FORBIDDEN,
    "Artifact Scythe": BanStatus.FORBIDDEN,
    "Performage Plushfire": BanStatus.FORBIDDEN,
    "Performage Damage Juggler": BanStatus.FORBIDDEN,
    "Jet Synchron": BanStatus.FORBIDDEN,

    # ===== LIMITED (1) =====
    # Only 1 copy allowed

    # Staples
    "Ash Blossom & Joyous Spring": BanStatus.UNLIMITED,  # Unlimited in MD
    "Maxx \"C\"": BanStatus.UNLIMITED,  # Unlimited in MD (key difference from TCG!)
    "Nibiru, the Primal Being": BanStatus.UNLIMITED,
    "Effect Veiler": BanStatus.UNLIMITED,
    "Infinite Impermanence": BanStatus.UNLIMITED,
    "Called by the Grave": BanStatus.LIMITED,
    "Crossout Designator": BanStatus.LIMITED,
    "Harpie's Feather Duster": BanStatus.LIMITED,
    "Monster Reborn": BanStatus.LIMITED,
    "Raigeki": BanStatus.LIMITED,
    "Reinforcement of the Army": BanStatus.LIMITED,
    "Foolish Burial": BanStatus.LIMITED,
    "One for One": BanStatus.LIMITED,
    "Upstart Goblin": BanStatus.LIMITED,
    "Terraforming": BanStatus.LIMITED,
    "Set Rotation": BanStatus.LIMITED,
    "Card Destruction": BanStatus.LIMITED,
    "Pot of Extravagance": BanStatus.UNLIMITED,
    "Pot of Prosperity": BanStatus.UNLIMITED,
    "Triple Tactics Talent": BanStatus.UNLIMITED,

    # Archetype specific
    "Sky Striker Mobilize - Engage!": BanStatus.LIMITED,
    "Sky Striker Mecha - Widow Anchor": BanStatus.LIMITED,
    "Sky Striker Mecha Modules - Multirole": BanStatus.LIMITED,
    "Nadir Servant": BanStatus.LIMITED,
    "Branded Opening": BanStatus.LIMITED,
    "Branded Fusion": BanStatus.UNLIMITED,  # Was limited, now unlimited
    "Tearlaments Kitkallos": BanStatus.FORBIDDEN,  # Banned in MD
    "Tearlaments Merrli": BanStatus.LIMITED,
    "Tearlaments Scheiren": BanStatus.LIMITED,
    "Tearlaments Reinoheart": BanStatus.LIMITED,
    "Primeval Planet Perlereino": BanStatus.LIMITED,
    "Kashtira Birth": BanStatus.LIMITED,
    "Kashtira Unicorn": BanStatus.LIMITED,
    "Kashtira Fenrir": BanStatus.LIMITED,
    "Kashtira Arise-Heart": BanStatus.LIMITED,
    "Pressured Planet Wraitsoth": BanStatus.LIMITED,
    "Spright Elf": BanStatus.LIMITED,
    "Spright Starter": BanStatus.LIMITED,
    "Floowandereeze & Robina": BanStatus.LIMITED,
    "Floowandereeze and the Magnificent Map": BanStatus.LIMITED,
    "Naturia Camellia": BanStatus.LIMITED,
    "Labrynth Labyrinth": BanStatus.UNLIMITED,
    "El Shaddoll Construct": BanStatus.LIMITED,
    "Salamangreat Gazelle": BanStatus.LIMITED,
    "Salamangreat Circle": BanStatus.LIMITED,
    "Orcust Harp Horror": BanStatus.LIMITED,
    "Danger! Nessie!": BanStatus.LIMITED,
    "Danger!? Tsuchinoko?": BanStatus.LIMITED,
    "Snake-Eye Ash": BanStatus.LIMITED,
    "Snake-Eyes Poplar": BanStatus.LIMITED,
    "Original Sinful Spoils - Snake-Eye": BanStatus.LIMITED,
    "Diabellstar the Black Witch": BanStatus.LIMITED,
    "WANTED: Seeker of Sinful Spoils": BanStatus.LIMITED,

    # ===== SEMI-LIMITED (2) =====
    "Branded Regained": BanStatus.SEMI_LIMITED,
    "Cyber Angel Benten": BanStatus.SEMI_LIMITED,
    "Emergency Teleport": BanStatus.SEMI_LIMITED,
    "Fire Formation - Tenki": BanStatus.SEMI_LIMITED,
    "Toadally Awesome": BanStatus.SEMI_LIMITED,
    "Swordsoul Emergence": BanStatus.SEMI_LIMITED,
    "Fossil Dig": BanStatus.SEMI_LIMITED,
}


class MasterDuelBanlist:
    """Manager for Master Duel banlist checks."""

    def __init__(self):
        self.banlist = MASTER_DUEL_BANLIST
        self._last_update = "April 2026"

    def get_status(self, card_name: str) -> BanStatus:
        """Get the ban status of a card."""
        # Check exact match
        if card_name in self.banlist:
            return self.banlist[card_name]

        # Check partial match (for cards with slightly different names)
        card_lower = card_name.lower()
        for name, status in self.banlist.items():
            if name.lower() in card_lower or card_lower in name.lower():
                return status

        # Default to unlimited
        return BanStatus.UNLIMITED

    def is_legal(self, card_name: str) -> bool:
        """Check if a card is legal in Master Duel."""
        return self.get_status(card_name) != BanStatus.FORBIDDEN

    def is_limited(self, card_name: str) -> bool:
        """Check if a card is limited (1 copy)."""
        return self.get_status(card_name) == BanStatus.LIMITED

    def is_semi_limited(self, card_name: str) -> bool:
        """Check if a card is semi-limited (2 copies)."""
        return self.get_status(card_name) == BanStatus.SEMI_LIMITED

    def get_max_copies(self, card_name: str) -> int:
        """Get maximum allowed copies of a card."""
        status = self.get_status(card_name)
        return status.value if status != BanStatus.UNLIMITED else 3

    def filter_legal_plays(self, plays: list[dict]) -> list[dict]:
        """Filter out plays that use forbidden cards."""
        legal_plays = []
        for play in plays:
            card = play.get("card", "")
            if self.is_legal(card):
                # Add warning for limited cards
                if self.is_limited(card):
                    play = play.copy()
                    play["banlist_note"] = "LIMITED (1 copy)"
                elif self.is_semi_limited(card):
                    play = play.copy()
                    play["banlist_note"] = "SEMI-LIMITED (2 copies)"
                legal_plays.append(play)
            # Skip forbidden cards entirely
        return legal_plays

    def validate_combo_line(self, combo: list[dict]) -> tuple[bool, list[str]]:
        """
        Validate a combo line against the banlist.
        Returns (is_valid, list of warnings).
        """
        warnings = []
        limited_cards_used = {}

        for play in combo:
            card = play.get("card", "")
            status = self.get_status(card)

            if status == BanStatus.FORBIDDEN:
                warnings.append(f"ILLEGAL: {card} is FORBIDDEN in Master Duel")
                return False, warnings

            if status == BanStatus.LIMITED:
                limited_cards_used[card] = limited_cards_used.get(card, 0) + 1
                if limited_cards_used[card] > 1:
                    warnings.append(f"WARNING: {card} is LIMITED - combo uses it multiple times")

            if status == BanStatus.SEMI_LIMITED:
                limited_cards_used[card] = limited_cards_used.get(card, 0) + 1
                if limited_cards_used[card] > 2:
                    warnings.append(f"WARNING: {card} is SEMI-LIMITED - combo uses it too many times")

        # Add notes for limited cards
        for card, count in limited_cards_used.items():
            if self.get_status(card) == BanStatus.LIMITED and count == 1:
                warnings.append(f"Note: {card} is LIMITED (only 1 in deck)")

        return True, warnings

    def get_banlist_summary(self) -> dict:
        """Get summary of banlist for display."""
        forbidden = [name for name, status in self.banlist.items() if status == BanStatus.FORBIDDEN]
        limited = [name for name, status in self.banlist.items() if status == BanStatus.LIMITED]
        semi = [name for name, status in self.banlist.items() if status == BanStatus.SEMI_LIMITED]

        return {
            "forbidden_count": len(forbidden),
            "limited_count": len(limited),
            "semi_limited_count": len(semi),
            "last_update": self._last_update,
        }


# Singleton instance
banlist = MasterDuelBanlist()


# Convenience functions
def is_legal_in_master_duel(card_name: str) -> bool:
    return banlist.is_legal(card_name)


def get_card_status(card_name: str) -> BanStatus:
    return banlist.get_status(card_name)


def filter_for_master_duel(plays: list[dict]) -> list[dict]:
    return banlist.filter_legal_plays(plays)
