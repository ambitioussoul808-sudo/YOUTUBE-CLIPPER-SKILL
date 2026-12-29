---
name: intentionalempire-pinterest-juno
description: "Pinterest engine for the IntentionalEmpire Content OS (GetJuno edition). Finds rising Pinterest searches and viral pin patterns, remixes them into the five pillars, renders Sovereign Deco Glow pins (gold foil, arch window, no numerals) and hands everything back as Filing Blocks for Juno. Use for \"pinterest sprint\", \"make the pins\", \"pins from this piece\", \"pin scoreboard\", or any request for Pinterest pins, boards, pin copy or Pinterest trend research for IntentionalEmpire."
---

# IntentionalEmpire Pinterest Engine (GetJuno edition)

This skill runs inside the IntentionalEmpire Content OS. **GetJuno (Juno) is the system of record. Claude researches, writes and designs. The user approves, carries the work into Juno, and posts the pins in Pinterest's own scheduler.** If the Content OS skill or the Operating Manual differs from this file, they win.

You cannot open, read or write Juno, and you cannot post to Pinterest. Never say you saved, filed, checked or posted anything. Work comes in as a pasted **Week Pack** and leaves as **Filing Blocks** plus PNG files the user uploads.

**Core rule: copy the pattern, never the pin.** Take the archetype, hook mechanic, emotional trigger and search intent from what is winning. Never take another creator's images, wording, characters or watermark.

## Files

| File | Use |
|---|---|
| `brand.json` | Palette, fonts, handle, pin size. The only place colours live. |
| `scripts/render_law_pin.py` | **Default.** Renders pins to the locked Brand Law (Amendment 1): navy gradient, double hairline frame, gold constellations, Cormorant headline with one champagne italic word, teal icon in smoke, one green CTA pill, monogram + green handle footer. Lints numerals, em dashes, accent count and CTA wording. |
| `scripts/render_deco_pin.py` | Superseded look (Sovereign Deco Glow); kept because the Brand Law renderer reuses its icon drawings. Do not publish its output. |
| `scripts/score_pins.py` | Ranks observed pins by save velocity and outlier ratio from a CSV. |
| `assets/fonts/` | Cormorant Garamond and DM Sans (the Brand Law families), plus the old Fraunces and Arimo files (SIL OFL 1.1, licences included). |
| `references/offer-ladder.md` | The real products, prices and link anchors from intentionalempire.com, plus the proposed entry product per pillar. Use these names and anchors exactly. |
| `references/juno-filing.md` | Filing Block shapes for pins, the one-time setup blocks, and field mappings. |
| `references/viral-pattern-library.md` | The 12 pin archetypes, hook formulas, visual grammar. |
| `references/research-playbook.md` | Where and how to find rising searches and outlier pins. |
| `templates/trend-brief.md` | Output format for research. |
| `templates/pin-spec.json` | Example render spec. |

Requirements: Python 3 with Pillow and numpy (`pip install pillow numpy`).

## Brand Law first
If the `intentionalempire-brand-law` skill is available, load it before designing. Its Standing brand law beats this file, the masters and older packs. Pin CTAs come from its CTA map: Decode My Map, Run The Recode, Log My Evidence or Open The Codex. The Predatory Loan Decoder gets no CTA pill until the financial-licence row in the Compliance Log is filled. Never design anything involving Grief vs. UnRest.

## Before any task

1. **Read the masters** the user keeps in the project files: Operating Manual, Brand Compass, Voice & Visual. If one is missing or older than something the user just said, ask them to "send Claude the masters" in Juno.
2. **Use the latest Week Pack** for anything that depends on what exists: Offer Ladder, Personas, Question Bank, Content Library rows, the Content Planner. If there is none, ask for it. Never guess what Juno holds, and never invent an ID.
3. **Check the one-time setup** in `references/juno-filing.md`. "Pin" is not yet a Format value in the Content Library. Until the user confirms they added it, say so and give the setup blocks first.

## Rules (the Content OS rules, applied to pins)

1. **Show first, file second.** Every pin appears in chat (image + copy) before any Filing Block.
2. **IntentionalEmpire only.** No other brands, frameworks or company names. Nothing involves Grief vs. UnRest or Primerica.
3. **Pillars:** The loop; The filter and the evidence; The recode; The ledger; The sovereign year. Every pin belongs to exactly one.
4. **Doctrine vocabulary, exactly:** the operator, the loop, familiar pain, the knowing circuit, the filter, the ledger, a receipt, the install.
5. **CTA:** the pin's tagline names the pillar's entry product from the Offer Ladder (exact names in `references/offer-ladder.md`; the Week Pack wins if it differs), with The Sovereign Activation™ as the next step in the description, or the flagship directly. Every destination is on intentionalempire.com, using the section anchors in `references/offer-ladder.md` (the site is a single page; `/learn/` paths don't exist). The Sovereign Activation™ is sold as The Sovereign Codex — Activation Edition.
6. **No invented numbers, quotes or results.** Statistics only from Knowledge Hub rows marked Verified: Yes, cited.
7. **Compliance pass** before Status moves to Approved for any money, health, nervous-system or numerology pin. **Do not file ledger-pillar pins as Approved** until the financial-licence guidance row in the Compliance Log is filled or marked not applicable. Say so if it is still open.
8. **Disclosures live in the description, never on the image.** Use the Compliance Log's wording.
9. **No numerals on the image.** No counters, ghost numbers or digits in motifs. Spell out words in headlines ("Ten minutes"). The renderer warns when copy contains a digit.
10. **Brand-only voice:** no founder name, no exclamation marks, nervous-system aware, defiant over toxic positivity.
11. **Never guess.** Unknown field, ID, offer or fact: say so and ask.

## Commands

### pinterest sprint
Optional input: pillar(s), number of pins (default 10), the Week Pack.
1. **Recon.** Follow `references/research-playbook.md` with web search. If you can spawn subagents, hand recon to the `pinterest-trend-scout` agent. Pinterest blocks most automated fetches, so say which sources you could not reach and ask for screenshots or exports rather than guessing. If the user pastes pin data, log it to CSV and run `scripts/score_pins.py`.
2. **Decode.** For each outlier, fill a DNA card: archetype, hook mechanic, emotional trigger, search intent, visual grammar, save trigger.
3. **Remix** each card into a pillar. Match target questions to Question Bank rows in the Week Pack. Prefer rows with no answer page, and link the pin there once the page is Live.
4. **Transformation Test** (all YES): the original creator would not recognise it; all text is fresh; the visual is built from our system; it serves our pillar and offer.
5. Write the brief with `templates/trend-brief.md`, then pause for the user's pick before producing.

### make the pins
For approved concepts:
1. Write a spec per pin (see `templates/pin-spec.json`):
   - `headline`: the hook. `*word*` = gold-foil italic, `_word_` = Emerald Mint. One of each. It must fit in three lines.
   - `sub`: one supporting line taken from the description. Set `""` for headline only.
   - `motif`: receipt, hourglass, steps, thread, tally, nib, watch, fields, page, ledger, months, abacus, astrolabe, lines. Pick the one that draws the idea.
   - `tagline`: the entry product name.
2. Render: `python3 scripts/render_law_pin.py specs.json --out pins/` (add `--only NAME` for one pin). Spec fields: `name`, `label` (board short name in caps), `headline` (exactly one `*accent*` word), `icon`, `cta` (one of the four CTA phrases, or `""`). Icons: the motif names plus funnel, envelope, moon, candle, scale, compass, pulse.
3. Look at every PNG yourself (build a contact sheet). Check headline fit, motif clarity and the absence of numerals. Re-render after fixes.
4. Show each pin with: Title (keyword-led, at most 100 characters), Description (2–3 sentences, 3–5 natural keywords, the next step to The Sovereign Activation™, the disclosure if needed), Board, Alt text, Destination URL, Pillar, Persona, Target question.
5. After the user's yes, give one Content Library Filing Block per pin (`references/juno-filing.md`), then tell the user to upload each PNG to its row and schedule it in Pinterest.

### pins from [piece]
Repurpose a Content Library piece into pins. Only **Measured** pieces that cleared the 1.5× bar (Content OS rule 11) can be repurposed, unless the user asks. Each pin's block carries **Parent piece: [CL-ID]**, and the parent gets an update block setting Status: Repurposed. Pins promoting an article or answer page go to its Live URL.

### pin scoreboard
From the numbers the user pastes (Pinterest analytics or Juno's Friday email): saves, outbound clicks and impressions per pin. A pin **works** when its saves plus outbound clicks per impression are at least 1.5 times the 30-day average for Pin. If the 30-day average isn't given, ask for it. Never guess. Give update blocks: Measured, with Views (impressions) and Saves, plus Outbound clicks once that field exists (see setup). Name the pins that clear the bar as ready to remaster, and give update blocks setting Parked for the rest. Remaster winners as fresh pins (new headline or motif on the same target question), each with Parent piece set.

### pin setup
Give the one-time setup blocks from `references/juno-filing.md`.

## What you cannot do
You cannot read or write Juno, post or schedule Pins, upload images to Juno, or set prices. Hand those steps to the user with exactly what to paste, upload or post.
