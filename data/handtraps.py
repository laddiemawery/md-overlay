"""
Hand Trap and Interruption Database

Contains information about common hand traps and how to play around them.
"""

# Hand traps categorized by their effect type
HAND_TRAPS = {
    # Negate effects
    "Ash Blossom & Joyous Spring": {
        "type": "negate",
        "triggers": ["search", "send_from_deck", "special_summon_from_deck"],
        "play_around": "Bait with less important search first, or use cards that don't search",
        "priority": 1,  # Most common
    },
    "Effect Veiler": {
        "type": "negate",
        "triggers": ["monster_effect"],
        "play_around": "Chain block with multiple effects, or use during opponent's turn",
        "priority": 2,
    },
    "Infinite Impermanence": {
        "type": "negate",
        "triggers": ["monster_effect"],
        "play_around": "Activate effects in different columns, or bait with expendable monster",
        "priority": 2,
    },
    "Ghost Ogre & Snow Rabbit": {
        "type": "destroy",
        "triggers": ["monster_effect", "spell_trap_effect"],
        "play_around": "Use effects that resolve even if destroyed, or chain to removal",
        "priority": 3,
    },
    "Ghost Belle & Haunted Mansion": {
        "type": "negate",
        "triggers": ["graveyard_effect", "banish_from_gy"],
        "play_around": "Bait with less critical GY effect first",
        "priority": 4,
    },

    # Interruption effects
    "Nibiru, the Primal Being": {
        "type": "board_wipe",
        "triggers": ["5th_summon"],
        "play_around": "Get negation before 5th summon, or end with fewer summons",
        "priority": 1,
    },
    "Droll & Lock Bird": {
        "type": "lock",
        "triggers": ["add_to_hand"],
        "play_around": "Search critical cards first before extending",
        "priority": 3,
    },
    "Maxx \"C\"": {
        "type": "draw",
        "triggers": ["special_summon"],
        "play_around": "Stop summoning or end on single negate, or negate Maxx C",
        "priority": 1,
    },
    "D.D. Crow": {
        "type": "banish",
        "triggers": ["card_in_gy"],
        "play_around": "Protect key GY targets or use multiple GY setups",
        "priority": 4,
    },
    "Ghost Mourner & Moonlit Chill": {
        "type": "damage_negate",
        "triggers": ["special_summon"],
        "play_around": "Summon non-critical monsters first to bait",
        "priority": 5,
    },
    "PSY-Framegear Gamma": {
        "type": "negate_destroy",
        "triggers": ["monster_effect"],
        "play_around": "Keep a monster on field, or chain block",
        "priority": 3,
    },
    "Called by the Grave": {
        "type": "negate",
        "triggers": ["graveyard_monster"],
        "play_around": "Use non-GY reliant starters",
        "priority": 2,
    },
    "Crossout Designator": {
        "type": "negate",
        "triggers": ["any"],
        "play_around": "Run diverse hand traps",
        "priority": 3,
    },

    # Board breakers
    "Evenly Matched": {
        "type": "board_wipe",
        "triggers": ["battle_phase"],
        "play_around": "Set cards face-down, or keep hand advantage",
        "priority": 4,
    },
    "Lightning Storm": {
        "type": "board_wipe",
        "triggers": ["empty_field"],
        "play_around": "Keep at least one card in S/T zone",
        "priority": 4,
    },
    "Droplet": {
        "type": "negate",
        "triggers": ["monster_effect"],
        "play_around": "Spread negates across multiple monsters",
        "priority": 3,
    },
    "Dark Ruler No More": {
        "type": "negate_all",
        "triggers": ["monster_effect"],
        "play_around": "Set backrow protection or have follow-up",
        "priority": 4,
    },
    "Forbidden Droplet": {
        "type": "negate",
        "triggers": ["monster_effect"],
        "play_around": "End on multiple negates or spell/trap negation",
        "priority": 3,
    },
    "Kaiju": {
        "type": "removal",
        "triggers": ["tribute"],
        "play_around": "End on multiple boss monsters or protection",
        "priority": 4,
    },
    "Lava Golem": {
        "type": "removal",
        "triggers": ["tribute"],
        "play_around": "End on single powerful monster or have recovery",
        "priority": 5,
    },
    "Sphere Mode (Ra)": {
        "type": "removal",
        "triggers": ["tribute_3"],
        "play_around": "Don't overextend, keep 2 or fewer monsters",
        "priority": 5,
    },
}

# Negate types on board
BOARD_NEGATES = {
    "Baronne de Fleur": {
        "negate_type": "omni",
        "uses": 1,
        "play_around": "Bait with spell/trap before critical monster effect",
    },
    "Apollousa, Bow of the Goddess": {
        "negate_type": "monster",
        "uses": "variable",  # Based on ATK
        "play_around": "Use spell/trap effects, or attack to reduce ATK",
    },
    "Herald of Ultimateness": {
        "negate_type": "omni",
        "uses": "unlimited",  # As long as fairies in hand
        "play_around": "Deplete hand with multiple threats",
    },
    "Hot Red Dragon Archfiend King Calamity": {
        "negate_type": "all_effects",
        "uses": "turn",
        "play_around": "Wait for next turn, or chain to summon",
    },
    "Branded Lost": {
        "negate_type": "fusion_protection",
        "uses": "continuous",
        "play_around": "Remove field spell first",
    },
    "Solemn Judgment": {
        "negate_type": "omni",
        "uses": 1,
        "play_around": "Bait with less critical summon/activation",
    },
    "Solemn Strike": {
        "negate_type": "summon_effect",
        "uses": 1,
        "play_around": "Use spell effects to extend instead",
    },
    "Skill Drain": {
        "negate_type": "all_monster_effects",
        "uses": "continuous",
        "play_around": "Remove before committing to combo",
    },
    "Imperial Order": {
        "negate_type": "all_spells",
        "uses": "continuous",
        "play_around": "Use monster effects or trap destruction",
    },
    "Anti-Spell Fragrance": {
        "negate_type": "spell_delay",
        "uses": "continuous",
        "play_around": "Set spells turn before, or use monster/trap removal",
    },
}


def get_play_around_advice(hand_trap: str) -> dict:
    """Get advice for playing around a specific hand trap."""
    if hand_trap in HAND_TRAPS:
        return HAND_TRAPS[hand_trap]
    return {"play_around": "No specific advice available", "priority": 10}


def get_common_hand_traps() -> list[str]:
    """Get list of most common hand traps sorted by priority."""
    sorted_traps = sorted(HAND_TRAPS.items(), key=lambda x: x[1]["priority"])
    return [name for name, _ in sorted_traps]


def get_negate_advice(card_name: str) -> dict:
    """Get advice for playing around a specific negate."""
    if card_name in BOARD_NEGATES:
        return BOARD_NEGATES[card_name]
    return {"play_around": "Bait with less critical effect first"}


def filter_suggestions_for_handtraps(
    suggestions: list[dict],
    active_handtraps: list[str]
) -> list[dict]:
    """
    Modify suggestions based on expected hand traps.
    Reorders and adjusts recommendations to play around them.
    """
    modified = []

    for sugg in suggestions:
        new_sugg = sugg.copy()
        adjustments = []

        for ht in active_handtraps:
            if ht not in HAND_TRAPS:
                continue

            ht_info = HAND_TRAPS[ht]

            # Check if this suggestion triggers the hand trap
            if sugg["action"] == "activate":
                if "search" in ht_info["triggers"] and ht == "Ash Blossom & Joyous Spring":
                    adjustments.append(f"May be Ash'd - {ht_info['play_around']}")
                    new_sugg["confidence"] *= 0.8

                if "monster_effect" in ht_info["triggers"] and ht in ["Effect Veiler", "Infinite Impermanence"]:
                    adjustments.append(f"Veiler/Imperm target - {ht_info['play_around']}")
                    new_sugg["confidence"] *= 0.85

            if sugg["action"] == "summon":
                if ht == "Nibiru, the Primal Being":
                    adjustments.append(f"Nibiru risk - {ht_info['play_around']}")
                    new_sugg["confidence"] *= 0.7

                if ht == "Maxx \"C\"":
                    adjustments.append(f"Under Maxx C - {ht_info['play_around']}")
                    new_sugg["confidence"] *= 0.6

        if adjustments:
            new_sugg["handtrap_warning"] = " | ".join(adjustments)

        modified.append(new_sugg)

    # Re-sort by adjusted confidence
    modified.sort(key=lambda x: -x["confidence"])

    return modified
