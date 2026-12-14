# SoftStatic: UX/UI Round 1, Phases 131–135

Asked for by the user on 2026-11-17: an audit of the whole game as a senior engineer would do it, then phases that make the UX and UI clearly better on phones and on a PC, with **menus in a 90s VHS style**, more fun and pull, and **no change to how the game plays or to its look and mood**. PLAN.md §0 holds throughout: palette keys only, the bitmap font, `update()` never draws, no allocations in hot paths, nothing blocks input, no jumpscares or harsh flashes. Every phase keeps `js/sim` and `data/` untouched unless it says so, so the replay hash and the pacing stay as in PLAN.md §8.5.

## 1. Audit (2026-11-17, headless Chromium at 1280×720 and an emulated phone, 0 page errors)

**Good, keep:** the title on tape; the world's art and light; the compact catch card with big phone keys; the fight's EASE/REEL word; the rooms; the phone's side controls with icons and words; the journal grid.

**Problems, by weight:**
1. **The pause menu is a flat list of 18–20 rows** mixing actions, sliders and switches (Resume, four volumes, eight switches, three pages, export, import). On a phone it shows 8 rows at a time and has to scroll; Journal and Chart are not in it at all. It is the most used menu and the hardest to read.
2. **The menus do not share the game's tape identity.** The title is a VHS tape (tracking bar, SP counter, chroma-split letters), but every panel after it is a plain dark box with a tab. The user wants the menus to feel like a 90s VCR's on-screen display.
3. **The shop's Buy list is one list of 64 items** ("1/64", "A/D page"): rods, reels, lines, lures, bait and gear mixed. Finding a lure means paging.
4. **Small breakages:** the catch card's NEW tab is half covered by the size medallion, and a loose `A/D  SPACE` hint floats on the card on a PC; the pier panel's flavour line is cut off ("The boat knocks against the pos"); on the chart, water names run over the lakes' outlines, and on a phone the place card covers a third of the chart.
5. **The title is only "press space".** There is no menu on the tape: no Continue, no Settings, no Controls before playing.
6. **Little pull between catches.** After the card closes nothing says what to chase next. The milestones exist (24, paid) but live two menus deep.

## 2. The phases

### Phase 131: The VCR menu skin
One change in `js/ui/panel.js`, so every panel gets it:
- **Frame:** the title tab reads like an on-screen display: bold capitals with a one-pixel red/teal chroma split behind them, and a small play mark.
- **Body:** faint scanlines (every other row a touch darker), drawn from palette keys.
- **Selection:** the chosen row keeps its lit edge bar and gains a blinking ▶ cursor, like a VCR menu.
- **Opening:** a panel rolls in with a brief tracking band (about 150 ms); none under *Reduce motion*, no flicker under *Reduce flashes*.

Done when: `dbg.uiCheck()` passes in PC and touch mode, the PC panels keep their sizes, and screenshots of each panel show the skin.

### Phase 132: A menu you can read at a glance
The pause panel becomes a VCR **MENU** with pages:
- **MENU:** Resume · Journal · Chart · Milestones · Fisher & dog · Settings ▸ · Controls · Save tape ▸
- **SETTINGS:** grouped under quiet headings (SOUND: Volume, Music, World, Effects, Sound, Dog barks · PLAY: Reel, Tips, Key hints · SCREEN: Text size, Reduce flashes, Reduce motion, Full screen, Vibration).
- **SAVE TAPE:** Export save, Import save.

Esc or Back on a page returns to MENU. A status line at the foot reads like a VCR: `▶ PLAY 19:12  FOGBOUND LAKE`. Every row keeps the row rule for taps. The MENU page fits a phone without scrolling.

Done when: `dbg.uiCheck()` passes, every old row is reachable, `--saves` PASS.

### Phase 133: Fixes and a shop that finds things
- The catch card: the NEW tab sits clear of the size medallion, and the stray hint is gone.
- The pier panel wraps its line.
- The chart: water names placed clear of their outlines; on a phone the place card is a slim strip.
- The shop's Buy window gets **tabs by kind** (Rods · Reels · Lines · Lures · Bait · Gear), switched with A/D or a tap.

Done when: `dbg.uiCheck()` passes, every item can still be bought, and the screenshots are clean.

### Phase 134: The tape's menu
The title gains a small VCR menu under the letters: **▶ PLAY** (or CONTINUE when a save exists) · SETTINGS · CONTROLS. Space or a tap anywhere still plays at once (never slower than today). SETTINGS and CONTROLS open their pages over the tape.

Done when: the title plays on one key or tap as before, and both pages open and return.

### Phase 135: Something to chase
- After a catch, the card's foot shows the nearest milestone's progress (`Fogbound Lake 3 / 12`), ticking up when this fish counts.
- The MENU page's status line names the next goal.
- Journal tiles for fish never caught at the present water and hour carry a small "here now" mark (from data the journal already shows).

UI only: no new rewards or rules.

Done when: `--milestones` PASS (unchanged), and `dbg.milestones()` agrees with the card's line.

## 3. After the round
Re-audit with the same screenshots, write the next round here, and continue.

---

# Round 2, Phases 136–138

## 4. Audit (2026-11-17, after round 1; a scripted session: tackle, cast, bite, hook-set, runs, card, milestone, a lost fish, travel, the cabin, controls, milestones; PC and phone, 0 page errors)

**Better since round 1:** every panel shares the VCR look; the MENU fits a phone; the shop has shelves; the card names a goal.

**Problems, by weight:**
1. **The HUD's messages talk over each other.** Why a fish got away is loose text at the top left (no plate, a different place from every other message), while the journal tip and the milestone line stack at the top centre. A lost fish, a tip and a milestone can all show at once.
2. **Travelling is a plain black fade.** The rest of the game now reads as a tape; moving between waters is the natural place for the tape to fast-forward.
3. **No sense of a sitting.** The MENU says what to chase but nothing says what this sitting has brought in, the small "one more cast" pull.
4. **The milestones page doesn't point at the goal** the MENU and the card name; you scroll a list of 24 to find it.

## 5. The phases

### Phase 136: One voice for the HUD
Every passing message is an OSD plate at the top centre, in one place and one style: why a fish got away, the tips, the milestone line. One shows at a time; a reason for a lost fish takes the tip's place while it shows, and the milestone line sits under it.

Done when: `dbg` forces each message and only one plate shows at the top centre; screenshots on PC and phone.

### Phase 137: Fast-forward between waters
The travel fade plays as a VCR fast-forward: `▶▶ FF` in the corner, the tape counter running, a few rolling static lines, then the new water's name as a channel card (`CH 03  BLACKWATER CREEK`) as it fades in. Same length as today, nothing waits on it; a plain fade under Reduce motion.

Done when: travel takes as long as before (`dbg.travel`), screenshots mid-travel, and Reduce motion gives the plain fade.

### Phase 138: This tape
- The MENU's foot shows this sitting's tape: fish landed, coins taken, the best fish (`TAPE  3 FISH  +87c  BEST 26 cm`).
- The milestones page opens scrolled to the next goal and marks it with the play mark.

UI only, counted from the catches the card shows; nothing saved.

Done when: the counts match a scripted sitting, and the page opens on the goal.

---

# Round 3, Phases 139–140

## 6. Audit (2026-11-17, after round 2; tackle, bite, fight, badge, the shop and Rusty, the cabin, controls, the picker; PC and phone, 0 page errors)

**Better since round 2:** one place for passing messages; travel reads as a tape; the MENU shows the sitting and the next goal.

**Problems, by weight:**
1. **The menus look like a VCR but sound like generic UI.** Opening a panel and travelling are silent apart from the row clicks.
2. **Some players will want the whole picture to read as tape** (the user's 90s VHS wish), but the game's look must stay as it is by default.
3. **The SETTINGS page's key hints run past its edge** on a PC (three hints in a 176 px panel).
4. (Looked at, left as is) The tackle panel is mostly empty on a fresh save, but sizing it to its content saves only two rows, because the hook's icon needs the room.

## 7. The phases

### Phase 139: Tape sounds
A cassette deck's key as a panel opens (a low click, a small thunk, a breath of hiss), and the tape winding on during travel. Quiet, on the effects bus, at or under the existing UI clicks.

### Phase 140: The Tape look
SETTINGS → SCREEN → **Tape look**, off by default: faint scanlines, a soft vignette and one slow tracking line over the picture, baked once and drawn in one call, only ever darker. It also fixes the SETTINGS page's hints.

---

# Round 4, Phase 141

## 8. Audit (2026-11-17, after round 3): a new player's first minutes
A fresh save played from the title with real keys and a 0.3 s reaction, doing exactly what the screen says.

**The finding:** in the first fights the word over the rod said **EASE: it runs, let go** whenever the fish ran. A player who did that lost **all three** fish hooked ("It threw the hook on a slack line"), because a run is not a reason to let go: only a tight line is (the angler bot that lands fish reels through runs and eases only above tension 0.55). The game taught the move that loses fish.

## 9. The phase

### Phase 141: The fight says what lands fish
The word over the rod says **REEL: keep it tight** by default and **EASE: line tight, ease off a moment** only while the tension is high (from 0.6 until it drops under 0.42, so it doesn't flicker). The Controls page says "hold to reel; ease off when the line glows". UI only: the fight is unchanged.

Done when: a scripted new player who follows the word lands the fish it hooks (2 of 2 in 86 s; the old word lost 3 of 3).

### Phase 142: Stop it at a depth
The same new-player run shows every cast sinking about 9 s to Fogbound's bed, and nothing ever says a tap stops it, though depth decides which fish come (the journal lists each fish's depths). A first-time tip, from the second cast after the first fish: **SPACE (REEL on a phone): tap to stop the lure at this depth**, done the first time a tap stops it.

---

# Round 5, Phase 143

## 10. Audit (2026-11-17, after round 4): a new player on a phone
A fresh save on an emulated iPhone, played with real touch events on the on-screen buttons (CDP), doing what the screen says: tap the tape to play, hold CAST, tap HOOK, hold REEL (easing only on EASE), tap SELL. It landed 2 of 2 in about 100 s with no page errors; the controls, card keys and words all worked by thumb.

**The finding:** the very first line a phone shows is "Add to Home Screen to keep your save and play full screen.", which takes the place of the tip that teaches casting, through the first cast. The first thing a new player needs is how to play.

### Phase 143: How to play first
The home-screen note waits until the first fish is landed; the first screen on a phone now says **CAST: hold the button, let go to throw**.

---

# Round 6, Phase 144

## 11. Audit (2026-11-17, after round 5): the mid-game
Four fish caught (420 coins), then the player only watches the screen.

**The finding:** first-time tips show one at a time, in order, and each stays until it is done. The journal tip ("J the journal: where and when each fish lives") stayed through all four catches and beyond, so the tips about Rusty's shop, the tackle panel and the chart never appeared. A player who doesn't open the journal never hears that coins buy gear or new waters.

### Phase 144: Tips take turns
A tip that is not one of the basics (cast, wait, reel in) steps aside after 25 s on screen, so the next can speak; the basics stay until done. Measured: journal → tackle at 26 s → shop at 52 s.

---

# Round 7, Phase 147

## 12. Audit (2026-12-11, the user's report: "some menus look wrong on some phones, and not every place on the chart can be tapped")
Every menu opened by script on eleven emulated screens in headless Chromium (iPhone SE, a 568×320 Android, iPhone 13 sideways and upright, Galaxy S8, Pixel 7, Pro Max, a foldable's 653×280 cover screen, iPad, and the SE and the small Android with Large text), screenshots read, then driven with real touch events.

**The findings:**
- **The chart:** on a phone the place card (on the UI layer, about half the screen wide) sat over a corner of the chart wherever it fitted, hiding two to five stops (Copperbend, the Pines, Russetwood, Wreckhollow or the Bait Shop by screen), and a tap there still chose the hidden stop instead of the card's button. The ESC key sat in the first free corner, over Tamarack Lake on screens with no margin. A stop took a tap only within 10 game px of its mark (about 19 CSS px).
- **Short lists:** on short screens (the foldable, 568×320, Large text) the MENU shows 4–6 of its 8 rows and SETTINGS 4–8 of 15; the rest scroll only by tapping a 12 px ^/v mark at the list's edge (not drawn at all when the edge row is a heading), and nothing scrolls by dragging.
- **The shop's lure list:** on short screens the item panel ran off the bottom of the screen (its keys cut off); the list's foot said `A/D page` on a phone and was a 16 px strip.
- **Others:** with Large text on a small phone the tackle panel ran off the screen's side; the journal's tiles ran under its hint row; the ESC key sat over the milestones page (not in the list of panels it keeps off); the pier's TAP hint was drawn over a milestone's line.

### Phase 147: Menus a thumb can use
- **The chart on a phone:** the card goes where it hides no stop (searched along the edges and across the picture, the margins too), never the chosen one, leaving a corner for the ESC key, which keeps off the stops as well. Its text sits beside one GO button (TRAVEL, GO IN, PAY 120c); ESC closes. Where no place hides nothing, a smaller card (the name over the button) and then the button alone. On the card a tap is the card's; elsewhere a tap takes the nearest stop within 26 CSS px of its mark or name.
- **Drag to scroll:** in a menu a touch acts when it lifts, so a finger can drag the MENU, SETTINGS, milestones, controls, journal, tackle panel and shop list a row at a time (a touch that moved chooses nothing); the MENU stops at its ends instead of wrapping. The ^/v marks show on heading rows too.
- **Fitting:** the shop's item panel stands beside the list (or under a one- or two-row list) when the two do not fit one over the other, and its foot is a thumb's height reading `< page >`; Large text on a phone only grows where the menus still fit (320 × 180 UI px); the journal shows fewer tile rows rather than tiles under its hints; the ESC key keeps off the milestones page; the pier's hint steps under a milestone's line.
- **The check:** `node tools/touch.js` taps every stop, every MENU and SETTINGS row (dragging to the ones out of view), the milestones, controls, journal, tackle panel and shop list on all eleven screens, and checks each panel is on the screen, clear of the ESC key, with rows of 26 CSS px or more.

---

# Round 8, Phase 148

## 13. Audit (2026-12-14, the user's screenshots from a phone after Phase 147: "letters flying out of the menus; the shop's list is still hard to move through")
The user's two screenshots (Brave on Android, about 762 × 371 CSS px): in Rusty's BUY/TALK/LEAVE box the LEAVE row is drawn half under the box's bottom rim; in the GEAR shelf the Snow Machine's state is cut to one line ("The ice opens once you have been out to"). A new check, `tools/fit.js`, watches one frame of every menu on twelve screens (PC normal, Large text and small window; eight phones and a tablet) and lists every run of text that starts inside a panel and leaves it, and every shop item whose words are cut.

**The findings:**
- **Rusty's choice box** was shorter than its three rows on every phone (its height did not follow the taller rows), so LEAVE fell out of it.
- **The shop's item panel** showed one line of an item's state: longer ones (why the ice is shut, why a rod is locked) were cut.
- **The shop's list** showed 3 rows on most phones (the item panel stacked under it), so a shelf of 46 rows was a long walk; a drag moved the chosen row, not the list, and the list jumped when the last row shown was tapped (so a second tap bought the next item); at Rusty's, a shelf shorter than the list (GEAR, one row) could not be turned by its foot at all; the shelf marks were tiny.
- **The cabin's line** while walking lay under the WALK button on small phones.
- **The controls page** with Large text on a PC ran its second column out of the panel; **the journal's page** on the foldable drew its last note line over the rim, and notes past the page were dropped without a sign.
- **The PC:** a click in a menu never chose a row (it pressed Space on whatever was chosen), and the wheel did nothing.

### Phase 148: Every letter in its panel, a list that moves under the finger
- Rusty's choice box holds its three rows (each row a band with its word centred); the item panel has two lines for an item's state, and beside the list up to six of description (a five-pack's title shortens to `Crankbait x5` where it must).
- The shop: where there is room the item panel stands beside the list and the list runs the screen's height (10 rows on a 762 × 371 phone, 9 on an iPhone SE, was 3); a drag or the wheel scrolls the list and keeps the choice; a tap leaves the list still; a scrollbar shows where you are; the foot has < and > buttons at its ends that turn any shelf.
- The cabin's line sits between the pad and the action button. The controls page stacks its two columns when they do not fit. The journal's notes stop at the rim and scroll (^ v marks; W/S, a drag, the wheel or a tap on the page's halves).
- The PC: a click picks a menu row, a stop or a button as a finger does (a second click does it), and the wheel scrolls every list.
- **The checks:** `node tools/fit.js` (no text out of its panel, no item cut, on 12 screens) and `node tools/touch.js` (now also the PC's mouse and wheel, the shop's drag, wheel, held view and shelf turning).
