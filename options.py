from dataclasses import dataclass
from Options import Choice, OptionSet, PerGameCommonOptions, Range, Toggle, DefaultOnToggle, Visibility, OptionGroup, T


class GameRegion(Choice):
    """What region is your game from?
    This will change names of items/locations to match the region"""
    display_name = "Game Region"
    option_PAL = 1
    option_NTSCU = 2
    default = 1

    @classmethod
    def get_option_name(cls, value: T) -> str:
        match value:
            case 1: return "PAL (Europe / Australia)"
            case 2: return "NTSC-U (US / Canada)"
            case _: return "ERROR"

class PartyGames(OptionSet):
    """Which party games do you want included?
(Board Game Island, Globe Trot, Mii of a Kind (Swap Meet), Spin-Off, Bingo)"""
    display_name = "Party Games"
    valid_keys = {"Board Game Island"}#, "Globe Trot", "Mii of a Kind", "Spin-Off", "Bingo"}
    default = {"Board Game Island"}#, "Globe Trot", "Mii of a Kind", "Spin-Off", "Bingo"}

class RandomiseBGISpots(Toggle):
    """Randomise the spots on Board Game Island (Credit of Dorian & Saulf)"""
    display_name = "Randomise Board Game Island Spots"

class SkillMinigames(Toggle):
    """Enables skill based minigames for each player type you've enabled"""
    display_name = "Skill Minigames"

class LuckMinigames(Toggle):
    """Enables luck based minigames for each player type you've enabled"""
    display_name = "Luck Minigames"

class SkluckMinigames(Toggle):
    """Enables minigames that aren't just skill, but also luck based for each player type you've enabled"""
    display_name = "Skill/Luck Minigames"

class ReactionMinigames(Toggle):
    """Enables reaction based minigames for each player type you've enabled"""
    display_name = "Reaction Minigames"

class PrecisionMinigames(Toggle):
    """Enables precision based minigames for each player type you've enabled"""
    display_name = "Precision Minigames"

class PuzzleMinigames(Toggle):
    """Enables puzzle minigames for each player type you've enabled"""
    display_name = "Puzzle Minigames"

class TrapChance(Range):
    """The chance a filler is swapped with a trap"""
    display_name = "Trap Chance"
    range_start = 0
    range_end = 99
    default = 20


wii_party_option_groups = [
    OptionGroup("Game Options", [
        GameRegion,
    ]),
    OptionGroup("Party Game Options", [
        PartyGames,
        RandomiseBGISpots,
    ]),
    OptionGroup("Minigame Options", [
        SkillMinigames,
        LuckMinigames,
        SkluckMinigames,
        ReactionMinigames,
        PrecisionMinigames,
        PuzzleMinigames,
    ]),
    OptionGroup("Miscellaneous Options", [
        TrapChance,
    ])
]


@dataclass
class WiiPartyOptions(PerGameCommonOptions):
    game_region: GameRegion
    party_games: PartyGames
    randomise_bgi_spots: RandomiseBGISpots
    skill_minigames: SkillMinigames
    luck_minigames: LuckMinigames
    skluck_minigames: SkluckMinigames
    reaction_minigames: ReactionMinigames
    precision_minigames: PrecisionMinigames
    puzzle_minigames: PuzzleMinigames
    trap_chance: TrapChance