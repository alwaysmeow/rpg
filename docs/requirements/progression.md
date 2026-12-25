# Character progression

These requirements support build discovery and meaningful trade-offs (BR-001 and BR-002 in the [vision](../vision.md)).

- **BR-008** Players specialize through a highly complex perk tree without selecting a class or subclass. Advancing along certain branches blocks access to others. For example, two initially available paths can become mutually exclusive as the player invests in one of them.
- **BR-009** The tree includes innate abilities, active and passive upgrades, and modifiers for both active and passive abilities. Players develop skills through tree choices. Repeated use alone does not advance a skill.
- **BR-010** Characters have many primary attributes that contribute to different gameplay formulas. Attribute choices should have consequences players can weigh when planning a build. The attribute list and formulas remain open.
- **BR-026** Players can choose root network perks that grant only primary attributes. Some other perks also grant attributes alongside their main benefits. This lets players invest directly in attributes or gain them while pursuing other goals. There is no separate attribute purchase system.
- **BR-011** Characters can receive blessings, curses and mutations as effects. Their sources, duration and interactions remain open.

- **BR-025** Players progress entirely through their builds. No character level is required to unlock a perk or improve equipment, and no level-up grants automatic bonuses. A display of total souls invested as a cosmetic level is an open idea with no confirmed purpose.

## Formula-changing perks

- **BR-079** Perks can change which attributes a formula uses and how the result scales with them. For example, a perk could replace linear scaling with quadratic scaling while keeping the same attribute. Players can inspect the original formula, the change introduced by the perk and the resulting active formula.

## Attributes outside combat

- **BR-072** Character attributes support persuasion, deception, intimidation, trade, lockpicking, trap handling, perception and knowledge of the world. They can change how players resolve encounters and which routes they take. For example, persuading a guard could open a route without a fight. These options should not replace combat throughout the game.

## Perk layout and starting choices

- **BR-020** The progression structure combines a single interconnected perk network with independent trees growing from it. Both are part of the same progression design.
- **BR-021** Players choose a starting perk from eligible basic perks in different regions of the network. Two new characters can therefore begin in different regions and have different development choices from the start.
- **BR-022** The root network contains basic, general-purpose abilities that are almost always accessible. Learning an entry perk opens its corresponding tree. Trees can develop specializations, modify a mechanic across its sources, or grant mastery of weapons, equipment or fighting styles.
- **BR-023** Specialized abilities are unlocked inside their parent tree and can have their own upgrade branches within it. For example, learning Pyromancy in the root network opens the Pyromancy tree. The player then learns Fireball there and can pursue its upgrade branch. Opening Pyromancy alone does not grant Fireball.
- **BR-028** Some perks require a minimum value in a character's own attributes to learn. Equipment bonuses do not count toward this threshold. For example, a character with 15 Intelligence and a ring granting 5 more cannot learn a perk requiring 20 Intelligence. With 20 Intelligence from the character alone, the requirement is met.

## Earning souls

- **BR-073** Every kill by the player awards souls, including kills of respawned enemies (BR-041).
- **BR-074** Selected quests, discoveries, story choices and obstacles overcome without combat can award souls. This allows different paths to support character growth without rewarding every action. Players can also consume designated items for souls.

## Learning perks

- **BR-024** Start with one shared resource for the root network, specialized trees and ability upgrades. Costs vary by perk. This keeps the economy simple while making breadth and depth compete for the same budget. For example, spending on a Fireball upgrade can leave too little to unlock another specialization.

“Souls” is a working name. Additional resources may be considered later. Whether resets use the same resource remains open.

To preserve discovery through play (BR-031), the game offers neither a sandbox for testing unpurchased builds nor a planner for simulating their results. Players discover how a new combination performs by investing in it and using it in play. The reset preview (BR-018) still lists removals and their cost.

## Incompatible choices

- **BR-019** Explicit incompatibilities prevent players from combining certain perks, making specialization a trade-off. For example, learning one perk can block another even when the player meets its path and cost requirements. A perk that blocks a whole branch and a limit on selections from a group are both forms of this rule.

Entire trees can be mutually exclusive. Individual perks within a tree can also exclude one another. Blocking perks occur only occasionally in the root network, keeping basic options broadly accessible.

Increasing the cost of one branch as the player invests in another is an idea under consideration.

## Revising a build

- **BR-017** Players can pay to reset individual perks. The total cost increases with the number of perks reset, so a small adjustment costs less than a major rebuild. For example, resetting two independent perks together costs more than resetting either one alone.

- **BR-018** When previewing a reset, propose resetting the selected perk and all direct and indirect dependents left without a valid path through learned perks. An alternative path preserves a perk only if its attribute requirements also remain satisfied (BR-029). Show the full set and its total cost before confirmation so the player can review the consequences. Cancelling leaves the build and resources unchanged.

For example, Fire Mastery leads to Fire Projectiles, which unlocks both Ignite and Explosion. Ignite leads to Eternal Flame. With all five learned, resetting Fire Projectiles proposes four resets. If another learned path reaches Ignite independently, both Ignite and Eternal Flame remain, and the price covers only Fire Projectiles and Explosion.

- **BR-029** Include every perk whose attribute requirements cease to be met after a proposed reset. Recheck both paths and attributes after each wave of removals until no further perks need to be added. Count each perk once in the preview and total cost.

For example, resetting a perk that grants 5 Intelligence drops the character from 20 to 15. A spell requiring 20 Intelligence joins the reset list even if it still has a valid path. An upgrade accessible only through that spell joins the same list.

- **BR-030** Resetting perks does not refund any souls spent learning them. This applies to both selected perks and those added by the cascade. The reset fee (BR-017) is a separate cost. For example, if the full reset list contains perks bought for 1,000 souls, the player recovers zero souls and still pays the displayed fee.

The reset fee currency and pricing formula remain open.
