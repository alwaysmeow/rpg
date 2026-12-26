# RPG product vision

## Project context

The project has two goals: build a playable original RPG and learn agent-assisted development. The second goal guides how we work. Player-facing requirements are recorded separately below.

The current experiment targets PC. Specific desktop operating systems and any future platforms remain undecided.

## Prototype evidence

Run `python3.11 main.py` to try the [first expedition](../dev/test_scripts.py). Open the perk tree with P, choose a starting perk, then press Esc to return to the world map. Select the Ruined Chapel and press Enter. Click a passage or press its number to travel. The altar encounter starts automatically.

After victory, return through the entrance, spend 10 souls on an upgrade and visit the chapel again. The [repeat expedition tests](../dev/tests/test_repeat_expedition.py) exercise both upgrades. For this prototype, defeat resets the build and unspent souls. A draw preserves them. Progress lasts for the current session.

## Confirmed player outcomes

- **BR-001** Players can explore a wide range of mechanics and discover how they interact. Finding synergies and designing a character build around them is the main source of enjoyment.
- **BR-031** Learning from mistakes is central to that enjoyment. Players commit resources to a build, see how it performs in play and use what they learn to guide later choices.
- **BR-002** Building a character repeatedly asks players to weigh competing benefits. A player should be able to explain both what a choice adds to their build and what they give up to take it.
- **BR-003** Combat runs largely automatically, while players retain control over target selection and ability use throughout the fight. For example, a player can switch targets mid-fight and choose when to use an ability. See [active abilities and autocast](requirements/combat.md).
- **BR-060** Players can build for different degrees of involvement in combat. A fully autonomous build can win fights without player input. With a more tactical build, choosing which ability to use and when can turn a loss into a win. Combat should place little emphasis on reaction speed.
- **BR-061** Players can pause combat at any time, inspect the situation and issue commands. Combat time stays frozen until play resumes. Players can speed up routine fights and return to normal speed. Slow motion is unavailable.
- **BR-062** Combat distinguishes melee and ranged fighting. An archer can specialize in keeping enemies at a distance or build for greater effectiveness at point-blank range.
- **BR-063** A character can be close to one opponent and far from another. In group fights, all pairwise distances must describe a geometrically consistent encounter.
- **BR-064** Players choose targets and actions without steering the hero directly. The hero automatically closes the gap when an action requires a nearer target. Abilities can also change the distance between combatants.
- **BR-065** The combat view must give players enough spatial information to make tactical decisions. For example, an archer facing several enemies should be able to tell which enemy is already close, which is approaching and which targets are in range of a chosen ability.
- **BR-004** Players have limited slots for weapons and clothing. When all compatible slots are full, equipping a new item means giving up the benefits of a currently equipped item.
- **BR-005** Equipment can modify stats, add effects, connect existing mechanics or change how existing rules work. This gives players ways to build around interactions between items and abilities.
- **BR-006** Items that introduce an entirely new mechanic should be exceptional. For example, changing how critical hits interact with burning uses existing mechanics. Introducing a new heat resource with its own overheating rules would qualify as a new mechanic.
- **BR-007** Legendary items should be stronger on average, while build synergy can outweigh rarity. This keeps well-matched rare items worth using. In the same encounter, a poison-focused character should perform better with a rare sword that boosts attack speed and poisoning than with a legendary soul-collecting sword that offers little synergy with poison.

## Audience and difficulty

- **BR-083** The current scope is exclusively single-player. Players can complete the entire game without other participants.
- **BR-084** Regular autosaves occur only in hubs. Players cannot manually save or load an earlier state to replay decisions.
- **BR-086** Quitting outside a hub suspends the current session, including during combat. On the next launch, play resumes exactly where it stopped. The suspended state cannot be reloaded after resuming. For example, quitting after spending a potion preserves that expenditure and does not offer a return to the last hub save.
- **BR-085** Hardcore mode follows the same save rules and gives the character one life. Death ends that playthrough.
- **BR-076** Progress should reward players who learn how mechanics interact. Careless build choices can cause serious setbacks. Some endings should be accessible with a basic understanding of the systems, while others demand deep knowledge of builds and synergies.
- **BR-077** A poor build can make restarting easier than recovery, but it must never force a restart. Even a struggling character must retain access to repeatable fights they can win to earn enough resources to revise their build (BR-041).

- **BR-078** Players can study the exact mathematics of gameplay, including formulas, coefficients, probabilities and the effects of perks on calculations. Detailed statistics and a combat log let players trace observed results back to those rules.
- **BR-087** Players can assess their build in a single fight (BR-031) by inspecting their damage per second (DPS), outgoing and incoming damage broken down by damage type and source, and the amount of damage they avoided broken down by type. For example, players can identify which source dealt the most damage to them and which damage type accounted for most of their own damage.

## Setting and atmosphere

The setting blends dark fantasy, a world in decline and religious themes. Dark Souls is the main reference for atmosphere. The central conflict and the beliefs of the people involved remain open.

- **BR-055** Players form their own moral judgments about the conflict. The story gives different sides perspectives that can change the meaning of the same event, without declaring one side good and the other evil. On a second playthrough, a player should be able to explain why someone might oppose a choice they once considered right.
- **BR-056** The protagonist starts as an ordinary person. Players choose no backstory at character creation. The protagonist discovers the world alongside the player, so both can learn why a conflict matters through their first encounters with the people involved.

## Playthroughs and replayability

- **BR-050** Each playthrough reaches a definite ending. By then, players should have several ideas for builds they want to try with a new character.
- **BR-051** The story should reward replay as much as character building does. Mutually exclusive quests can lead players through substantially different storylines. Two completed playthroughs can each contain a major quest line unavailable in the other.
- **BR-052** Players cannot count on visiting every location in a single playthrough. A location explored in one story can be inaccessible in another, leaving places to discover on future runs.
- **BR-053** Playthroughs share an opening premise. Choosing different sides reveals different parts of the same world, so a later playthrough can change how the player interprets familiar events.
- **BR-054** Alongside the main conflict, players can pursue self-contained, mutually exclusive storylines. Some milestones require specific character attributes, so building a character can open or close narrative paths.
- **BR-057** The scale of the story can vary across playthroughs. An ordinary protagonist can reach a personal resolution in one story and attain godlike power or reshape the laws of the world in another.
- **BR-058** No ending is canonical. Some endings are substantially harder to reach and reveal more about the world, rewarding deeper exploration across playthroughs. An ending that reveals more does not invalidate the others.
- **BR-059** Each playthrough starts fresh. Only the player's own knowledge carries over. Any ending is possible on a first playthrough if the right circumstances arise. No ending requires a previous completion, discovery or unlock.
- **BR-082** Every playthrough starts with all main storylines available. Player choices can close those paths, but random events alone cannot. A few exceptionally rare endings may depend on circumstances that do not arise in every playthrough.

Illustrative example for BR-054: serving a devil could exclude a paladin storyline. Becoming the paladins' leader could require exceptionally high holiness and zero darkness. The setting, roles and attributes in this example are undecided.

The owner's rough estimate is that a player might finish two playthroughs in 50 hours. This is not a duration target.

## Visual presentation

- **BR-066** Exploration and story events unfold primarily through text, with atmospheric illustrations that convey the character of each place.
- **BR-067** Combat shows animated characters against a backdrop depicting the current location. For example, a fight that breaks out in a ruined chapel should remain recognizable as taking place in that chapel. The scene must keep tactical information readable (BR-065).
- **BR-068** Use dark, gothic pixel art throughout the game, including narrative illustrations, combat backgrounds and characters. Animation and visual effects may move beyond a strict pixel grid to give scenes a contemporary feel while keeping the underlying artwork recognizably pixelated.

## World and exploration

The world consists of several hubs and distinct locations that open up gradually. It has no continuous open world. Players choose among available destinations, explore unfamiliar places and pursue quests. Locations can combine combat with text-based storytelling.

Only story progress advances events in the wider world. There is no world clock, so players can explore without losing opportunities to elapsed time.

Hubs are safe, inhabited places to recover, prepare, trade and follow storylines. Player decisions can change who lives there and which services and quests are available. Managing a personal base is outside the game's scope.

Exploration is primarily text-based. Players move through a graph of connected places and events. Some routes allow backtracking, others are one-way, and connections can disappear during a visit. See [world and exploration](requirements/world.md).

Players normally have to find their way back to an exit. A consumable or an acquired teleportation ability can provide an alternative way back to a hub.

In combat, the default retreat ability takes time. Items and other abilities can offer escape options, while some opponents can prevent retreat.

Returning to a location can reveal the consequences of earlier events, including a return to peaceful life. Some locations stay as the player left them, some allow ordinary enemies to respawn, and others cannot be revisited.

Players can earn souls and items from respawned enemies to recover from mistakes. Exploring new locations should remain more rewarding than farming familiar ones.

In standard play, death returns the character to a hub. Reclaiming unspent souls requires reaching the place of death before dying again. If that place becomes permanently inaccessible, the souls are lost. World changes and inventory persist, including spent consumables. A surviving boss regains full health and ordinary enemies respawn according to location rules.

## Character builds and scope

Players choose a starting perk from different regions of a shared network. This network offers broadly accessible basic abilities and entry points into specialized trees. Within a tree, individual abilities can have their own upgrade branches. Mutually exclusive trees and perks shape specializations without explicit classes or subclasses.

Path of Exile is the primary reference for perk tree design.

- Players can pay to reset individual perks. Larger changes cost more, and spent souls are never refunded on reset. See [character progression](requirements/progression.md) for perks, attributes and character effects.
- [Equipment](requirements/equipment.md) covers slots, abilities, maintenance and ways to keep a favorite item useful as the build develops.
- Character progression comes entirely from developing the build. Character levels have no planned gameplay role.

- Attributes shape choices in dialogue, trade and exploration. Noncombat solutions can change the course of a playthrough, though combat remains part of the overall experience.
- Every kill earns souls. Selected achievements outside combat and consumable items can also provide souls.
- **BR-075** Silver is the standard currency for everyday trade. Souls fund character progression and can also pay for goods from certain merchants or for some magical services. Spending souls on a service can delay learning a perk.

“Souls” is a working name for an abstract gameplay resource. Earning and spending it carries no inherent narrative or moral significance.

Playable races are currently outside the plan. Companions and pets may be reconsidered later.

## Build design principles

Across the game, use all six forms of trade-off to support BR-002.

- Allocate scarce resources among competing upgrades.
- Choose between mutually exclusive mechanics.
- Accept a weakness in exchange for a strength.
- Choose which options occupy limited slots (see BR-004).
- Specialize in some encounters at the expense of others.
- Invest in less desirable prerequisites to unlock a desired mechanic.

- **BR-080** Discovering and assembling a build powerful enough to trivialize major encounters is a core player goal. Both identifying the synergy and putting it together should be challenging. A build that defeats bosses in seconds through intended interactions can be a successful outcome.
- **BR-081** Build reproducibility varies. Players can reliably assemble the core of some builds, while others require adapting to the items and opportunities available in each playthrough. Recreating an exceptionally powerful build that depends on many specific components should be extremely unlikely, even with full knowledge of how it works.

When balancing item effects and other mechanics, consider how easily players can discover and assemble dominant combinations alongside their eventual power.

## Ideas under consideration

- Players could destroy a useful magical artifact for souls, giving up its powers to invest in their build.
- One ending might be reachable with very little combat.
- A shared one-dimensional battlefield could keep distances consistent.
- Some side-quest locations could appear at random, independently of player decisions.
- The chance of a successful retreat could depend on the circumstances of the attempt.
- Progression is likely to have practical limits. A character can eventually exhaust the perks available to their build. Any limits on earning souls must preserve recovery from poor build choices (BR-077).
- Investing in one branch could make another more expensive to develop.
- A talisman slot could supplement the confirmed equipment slots.
- A rare sword with many sockets could outperform a legendary sword in a specific build through carefully chosen gems (BR-007).
- Only legendary items might introduce entirely new mechanics (BR-006).

## Open decisions

- Should combatant positions be shown directly on the battlefield or on a separate distance scale?
- What motivates the protagonist to set out at the start of the story?
- How strongly should a character's build constrain the paths through the main conflict?
- What can players learn about an unfamiliar location before entering it?
- How should the rewards for combat and noncombat solutions compare?
- What else can trigger enemy respawns besides player death, and can enemies respawn indefinitely?
- When does a reset reopen a blocked branch?
- How should socket availability vary with item rarity and unique effects?
