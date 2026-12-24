# EPISODE — POTATO CHIPS: REVENGE NEVER TASTED SO GOOD
Read SERIES_STYLE.md first; its style/engine/QA rules are mandatory. Implement a finished editable cinematic, not advice. Reuse existing working project systems. Episode-specific instructions override generic defaults; no changes to previous episodes.

## Target / plot
60.0s English 9:16. Classic blocky Roblox, stylized 1853 Saratoga Springs restaurant. A demanding diner rejects fries twice; chef tries absurdly thin slices as revenge, diner loves them, crowd demands more, chef overwhelmed; modern bag-of-air joke. Popular disputed George Crum legend; label as legend, not verified invention. Original plot retained; reference-inspired expressive poses, dramatic warm particle reveal and exaggerated crowd payoff (creative adaptation, not a claim about real events). No photoreal food/humans; no magic transformation required.

## Sets / cast
- Restaurant: stylized warm timber room, textured boards, pale tablecloths, simple plates/cutlery, tall windows, candles, doorway into kitchen; 6–8 blocky period diners. Warm gold light, soft shadows, clear central aisle. No clutter competing with action.
- Kitchen: connected doorway, counter, oversized potato baskets, chopping board, knife, cast-iron stove/pan, copper pots, salt bowl, shelves, steam. Clearly distinct states: thick fries, thin fries, pale rounds, golden curled chips. Chips thin irregular mesh/parts, warm yellow, darker rims; visible silhouette, not realistic PBR food. Build hand anchors and plate states.
- Modern store: bright stylized tiled aisle, colorful fictional bags, clean shelves; oversized bag mostly empty. No real logos. Short final scene.
- G (George Crum): R6-look adult, medium-brown skin, dark blocky hair, small moustache/sideburns, white shirt/cream apron/dark pants; calm -> eyebrow raise -> angry -> mischievous -> shocked -> exhausted. Respectful depiction. Warm adult male voice.
- C (customer): adult, light skin, dark hair/moustache, black coat/burgundy waistcoat/bow tie/pocket watch; square arm gestures, disgust -> rage -> suspicion -> delight. Pompous theatrical voice.
- W (waiter): slim-look block character, white shirt/black vest/bow tie, dark hair; nervous, polite; young adult voice.
- T (teen): modern dark hoodie, blocky dark hair, casual pants/sneakers, deadpan; match general hoodie silhouette in candy reference without copying identity if unavailable.
- N (narrator): unseen, brisk playful English. Diners diverse simple faces/costumes; react in coordinated waves. All speaking voices provisional pending actual reference audio or existing series audio assets.

## Timeline — absolute seconds
Each row begins a 1s action interval; maintain interpolated motion and hold shots across consecutive rows. N/G/C/W/T above; CU=close-up, ECU=extreme CU, OTS=over shoulder. Exact dialogue in quotes; duration may span following intervals, pre-measure clips and fit without overlap. Narration/dialogue balance adapted to visual reference; no invented voice assets.
```text
00 ECU thick fries; C shoves plate; scrape; immediate visual hook.
01 Tilt to C, palm slam; N: "Legend says potato chips were born from revenge."
02 Pull back to W; diners turn in coordinated wave; hold C in frame.
03 Small caption through 05: "According to legend — Saratoga Springs, 1853"; C points.
04 C: "These fries are TOO THICK!" angry face swap, straight arm jab.
05 C lifts thick fry on hand anchor; looks disgusted.
06 C: "Do I look like a horse?!" Toss fry to plate, follow-through.
07 W nervous blink, shoulders lean back; diners freeze briefly.
08 W: "Right away, sir!" Collect plate, turn.
09 Track W quick blocky walk through kitchen doorway; footsteps.
10 Cut wide kitchen; G prepares potatoes, warm stove/window contrast.
11 W enters, plate aligned to hands.
12 W sets plate down: "He says they're too thick."
13 CU G raises head, brow changes to confused.
14 G: "Too thick?" raises fry; pause.
15 G sighs, broad controlled chopping poses; thinner fries appear.
16 CU thinner fries enter pan; small bubbles/steam/sizzle.
17 Match cut cooked fries; G slides plate toward W.
18 Restaurant; W places plate; C leans in.
19 C raises fry, squints, shakes head in two beats.
20 C: "STILL TOO THICK! Is your chef blind?" arm jab.
21 OTS G from doorway; C shoves plate away; ambience dims.
22 ECU G narrowed eyes; suspense hit; cooler shadow/amber rim.
23 G turns toward potato basket; N: "So the chef decided to get revenge."
24 Slow push on mischievous grin; hold suspense.
25 G grabs oversized potato: "You want thin?"
26 Low heroic angle, raises potato: "I'll give you THIN!"
27 Dramatic percussion; cut macro potato/board; warm light intensifies.
28 Controlled straight-arm slicing; pale rounds appear on board.
29 Faster repeat chopping with rhythmic hits; pile grows, no jitter.
30 G holds thin round in light; readable silhouette, proud smile.
31 Track hand carrying slices toward pan; steam.
32 Slices drop into oil; stylized bubble particles/sizzle.
33 CU slices swap into curled gold chips; amber glow builds.
34 G lifts chips on utensil; controlled oil droplets.
35 Hero salt shower: gold particles catch light, slight slow-motion feel.
36 G plates chips: "Let's see him complain now!" smug face.
37 Track W carrying plate through doorway toward C.
38 Overhead plate reveal: oversized clear golden chips, warm highlight.
39 C suspicious eyebrow; lean toward plate.
40 C: "What is THIS?" reaches for chip.
41 ECU anchored chip approaches mouth; anticipation; music fades.
42 Bite/state swap, loud CRUNCH; brief silence.
43 CU C chewing, face swaps neutral->wide eyes; hold.
44 G at doorway, crossed block arms, smug grin; hold.
45 C whispers: "Oh. My. God."
46 C stands, arms spread: "THIS IS AMAZING!" music/amber lift.
47 G face changes grin->shock; arms drop; short reaction hold.
48 C eats another chip, waves diners over.
49 Wide: coordinated diner head turns/raised arms; "I want those too!"
50 Second diner: "Another plate!" more arms rise.
51 Crowd orders in rhythmic waves; readable excited poses; N: "His revenge became a hit."
52 W rushes back with order slips; G steps back.
53 Wide payoff: absurdly tall potato baskets, many golden plates; W adds one; no random physics.
54 G deadpan to camera: "What have I done?" crowd silhouettes celebrate behind.
55 Macro gold chip fills portrait; match cut same shape on modern bag; warm particle wipe if useful.
56 Reveal store; N: "A legendary snack was born."
57 T opens oversized bag; crinkle; leans toward opening.
58 Top-down POV bag contains only a few chips; cut T disappointed.
59 T looks into camera: "Now they sell air." comic hit; black at 60.000.
```

## Direction / finishing
- Color arc: bright honey/wood restaurant -> cooler tense shadows/amber stove -> gold cooking reveal -> warm celebratory crowd -> bright modern store. Reference-style expressive light/FX, no neon in period set. Stylized surfaces, no photoreal anatomy. Camera establish via pullback early, hold expressions and reveal, use coherent screen directions; avoid cutting every second.
- Rig faces via simple eyes/brow/mouth swaps; broad block limb gestures, anticipation/follow-through; no separate fingers or realistic lips. Group diners move in coordinated waves (pizza reference). Plate/knife/chip anchors deterministic; match-cut cooking states, no physics pile collapse. Maintain continuous positions between shots. Large readable food models; central portrait composition.
- Audio: 00–22 light comic period instrumental, 23–36 suspense/percussion, 37–41 anticipation, 42–45 near silence after crunch, 46–54 upbeat, 55–60 modern comic. SFX plate scrape, slam, footsteps, chatter, chop, fry, salt, crunch, slips, bag, ending hit. Licensed/original only. Narration + character voices distinct; actual audio unavailable: verify timing before record, report if placeholders. Caption option on: uppercase white black stroke, red/cyan key words, 1–2 short lines, lower safe area, match actual speech; caption legend separately. No caption overlap with faces or food.
- Use the Blender cloud engine and reference style QA. In addition, verify 60s exact, all 60 timeline rows, visible chip states, grip continuity, audience wave, crunch silence, final joke, historical legend label, no HUD or render errors. Deliver editable implementation, timeline, actual tests, dependencies and concise run/record steps. Do not claim generated audio, renders or Blender execution unless verified. Begin implementation now.
