# Fighting Spirit — game design (owner direction, 2026-12-12)

This file holds the owner's decisions. Loop agents may not change it; only the owner (via `loop/owner-notes.md`) can.

## Pillars
- **Third-person, open world**, built around **combat**: martial-arts fighting in the style of Dragon Ball Sparking
  (fast, burst dashes, combo strings, ki techniques, a dynamic camera). Combat is the core and everything else supports it.
- **MMO-style progression**: levels, gear/cosmetics later, and **three talent trees**:
  - **Physical**: striking power, combo length, footwork, guard, body toughness, reading opponents' bodies.
  - **Chi**: ki pool, charge speed, ki blasts and techniques, aura and aura sense, flight later.
  - **General**: movement, stamina, recovery, utility, and non-combat perks.
  - Points come from levelling. Deeper tiers need points spent in the same tree, so builds differ.
  - Talents are data (JSON) granting **GAS** abilities, effects and attribute modifiers. No talent is hard-coded.
- **GAS (Gameplay Ability System) is the foundation** for every action, resource, buff and talent.
- Controller first, mouse and keyboard supported.
- No Dragon Ball names, characters or art. The style is inspired by it, nothing is copied.

## First area: the Training Yard (reference `loop/reference/training_yard.jpg`)
This is the starting area and the hub the open world grows outward from. Read off the reference:

- **Camera of the reference**: an elevated three-quarter view, about 9–12 m high, looking down about 25–30°,
  facing roughly "north" across the yard. The scenario camera `refcam` must reproduce this framing.
- **Cabin** (left-centre): a single-storey log/plank cabin with weathered grey-brown vertical boards and a steep
  brown-shingle gable roof. A **stacked fieldstone chimney** stands on its right gable end. A **covered front porch**
  runs along the left-front with square posts, a railing, steps down to a stone path, and potted flowers.
- **Raised wooden deck** right of the cabin: about 40 cm high, with two small step sets.
- **Wooden wing-chun dummy** on a post in front of the deck.
- **A-frame with a hanging heavy bag** (a light canvas bag) behind the deck.
- **Striking posts**: tall wrapped posts in a loose cluster (about 1.2–1.8 m tall).
- **Plum-blossom posts**: a grid of short wooden stumps in the foreground (about 0.5–1.0 m), used for a balance and footwork drill.
- **Sand sparring ring**: a circular sand/dirt clearing about 6–7 m across with a ring of rounded stones, lower right.
- **Pergola / shelter** on the right: rustic slatted roof, bench, table, buckets, plus an **agility/climbing frame**
  (ladder-like racks) beside it.
- **Split-rail fences** with a plank **gate** in the foreground. A **gravel drive** enters lower left, with a stepping-stone path and flower beds.
- **Background**: vegetable-garden rows, an orchard in rows, weeping willows, open pasture with fence lines,
  rolling hills, a misty tree line and a hazy pale sky.
- **Light and mood**: warm low sun (early morning or late afternoon) from back-left, soft long shadows, light haze,
  saturated greens, and weathered wood. The look is realistic-stylised and peaceful.
- **Gameplay purpose**: every training prop is functional. The bag, dummy and posts are strike targets, the ring is
  the sparring circle, the plum posts are a footwork course, and the pergola is the trainer's spot.

## Test character
The UE5 Manny mannequin (about 180 cm) stands in for every fighter until the real stage bodies exist. All proportions are
judged against him: door about 200 cm, porch rail about 95 cm, fence about 110–120 cm, heavy bag bottom about 90 cm.
