# Filing pins into Juno

Every block follows the Content OS shape: one block per record, exact table and field names, IDs in link columns, `ID: new` for new rows. Write every value yourself; never ask Juno to decide a field.

## One-time setup (give these on "pin setup", or the first time pins are filed)

Two changes are made by the user in Juno's table settings, not by a Filing Block. Say this in plain words before the blocks:

1. Add **Pin** to the Format options in 2 Content · Content Library.
2. Add a number field **Outbound clicks** to 2 Content · Content Library (Pinterest's main traffic signal; there is no existing field for it). Until it exists, report outbound clicks in chat only.

Then register the commands:

```
FILE TO JUNO
Table: 5 System · Command Library
Action: create
ID: new
Command: pinterest sprint
Who runs it: Claude
What it does: Researches rising Pinterest searches and outlier pins, decodes their pattern and remixes them into the five pillars as pin concepts.
Needs approval: Yes
```

```
FILE TO JUNO
Table: 5 System · Command Library
Action: create
ID: new
Command: make the pins
Who runs it: Claude
What it does: Renders approved pin concepts in the Sovereign Deco Glow style and returns pin copy with Content Library Filing Blocks.
Needs approval: Yes
```

```
FILE TO JUNO
Table: 5 System · Command Library
Action: create
ID: new
Command: pins from [piece]
Who runs it: Claude
What it does: Repurposes a Measured Content Library piece into pins, each with Parent piece set.
Needs approval: Yes
```

```
FILE TO JUNO
Table: 5 System · Command Library
Action: create
ID: new
Command: pin scoreboard
Who runs it: Claude
What it does: Reads pin analytics, applies the 1.5x bar and files Measured, Parked or remaster updates.
Needs approval: Yes
```

If the Command Library uses field names other than Command, Who runs it, What it does and Needs approval, ask the user for them before giving these blocks.

Remind the user to add the four commands to the Operating Manual in Juno.

## A pin (new Content Library row)

```
FILE TO JUNO
Table: 2 Content · Content Library
Action: create
ID: new
Title: [pin title, at most 100 characters]
Status: Approved
Format: Pin
Pillar: [one of the five pillars]
Persona: [PER-ID]
Offer: [OFF-ID of the entry product]
Target question: [QB-ID]
Primary keyword: [KW-ID]
Parent piece: [CL-ID, only when repurposed]
Funnel stage: [as the Operating Manual defines it]
Origin: New
CTA offer: [entry product name] then The Sovereign Activation™
SEO title: [same as Title]
SEO description: [the pin description]
Publish date: [YYYY-MM-DD]
Voice check: Yes
Compliance check: [Yes, or No with the open item named in chat]
Vault notes: Board: [board name] · Destination: [intentionalempire.com URL] · Image: [file name].png · Alt text: [alt text]
Draft doc: create a document with the text below and link it
---
TITLE: [title]
DESCRIPTION: [description, disclosure at the end if needed]
ALT TEXT: [alt text]
BOARD: [board]
DESTINATION: [URL]
IMAGE: [file name].png (headline on image: [headline])
```

Rules:
- Status is **Approved** only when the voice check and compliance pass are clean. Otherwise use **Drafted** and say what is open.
- Ledger-pillar pins stay **Drafted** while the financial-licence guidance row in the Compliance Log is open.
- If an ID is not in the Week Pack (Persona, Offer, Target question, Primary keyword), leave the field out of the block and ask. Never invent one.
- If the Operating Manual has no Funnel stage values for pins, ask.

After the blocks, tell the user to: upload each PNG to its row in Juno; post each pin in Pinterest's scheduler on its Publish date to its board and destination; then file the Live URL.

## After posting

```
FILE TO JUNO
Table: 2 Content · Content Library
Action: update CL-[id]
Status: Published
Live URL: [pin URL the user gives you]
```

## Scoreboard updates

```
FILE TO JUNO
Table: 2 Content · Content Library
Action: update CL-[id]
Status: Measured
Views: [impressions]
Saves: [saves]
Outbound clicks: [clicks, only once the field exists]
Leads: [only if the user gives a lead count]
```

Then, per rule 11, one more update per pin: name the winners (ready to remaster); file `Status: Parked` for the rest. Winners become new pins, each with Parent piece set, and the parent gets `Status: Repurposed` once the children are filed.
