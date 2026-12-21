# Coding standards

The rules code in this repo follows. Each rule has its reason. Code reviews (D202) check changes against this file and against `docs/tickets/README.md`. Started 2026-11-10 (LG-051), from DECISIONS, past bugs and the ticket rules.

## Node trees

- **Bump the version after any node change.** `CAVE_VERSION` (features.py) for caves, `GROUP_VERSION` (nodes.py) for landscapes. Otherwise old files and the prebuilt library keep the old tree, and the change looks like it did nothing.
- **Rebuild `node_groups.blend` after a `GROUP_VERSION` bump**, with `bash tests/blender.sh -b --factory-startup -P tests/build_library.py`, and commit it. T24 fails until you do.
- **Bump the version again after any node edit made after the library build.** LG-092 rebuilt the library at the same 157 after a late node edit; T24 passed, but a file already holding 157 keeps the old tree.
- **Check that the bump landed.** Read the constant back after editing. Several bumps silently failed because of line-ending mismatches.
- **Never reuse a node-builder name in the same function** (for example `inner`). A second use quietly rewires the first.
- **Clamp a mask read from an image at both ends.** Cubic sampling overshoots past 0 and 1 at sharp edges; `lg_talus` clamped only the top until the LG-080 review.
- **Bound every seed** with `FLOORED_MODULO 100` before it feeds noise. Big seeds make the noise sawtooth.
- **Set a node's data type before linking its sockets** (Raycast, Store Named Attribute, Field on Domain). Changing the type swaps the sockets and drops the links.
- **Reach for the SDF stage only where shapes fold back** (caves, overhangs). Everything else stays a heightfield. A dense volume over a whole landscape is billions of voxels (D9).
- **Cave mesh normals point into the rock.** Flip after Grid to Mesh. With flipped normals the rock reads as solid and pieces squash flat.

## Look and geometry

- **Every shape traces to a reference.** Put a side-by-side board in `docs/m5/` (or the milestone's folder) before showing Mike. Mike's markups mark problems; they are not feature references.
- **Keep polygons lean, and never leave floating pieces.** Scattered pieces may sink into the ground, but must not hang in the air.
- **Mesh holds primary and secondary volume only.** Fine lines, beds, cracks and wear go to M7 materials (D157, D163).
- **Each Detail Level keeps the quality approved at it.** Higher face counts are fine; speed comes after quality (D196).
- **Never rename, prefix, regroup or tag** anything in a user's file. Naming belongs to KitBash and 3dam.
- **Shape drawn features after erosion, not before.** Erosion cuts drawn walls into gully combs; LG-090's troughs held only when carved after the finishing smoothing, before the rockfall.
- **Every erosion step scales with Erosion Amount** in `_erosion_settings`, like scree and uplift; LG-090's trough skipped it until code review.
- **Do not add fine detail back onto carved ground.** Mask it off the carve; putting the uncut ground's detail back notched LG-090's rims (teeth 37 -> 34 once masked).

## Finding and fixing problems (learned from Fable's LG-061 and LG-064 work, 2026-11-11)

- **Count the failures before fixing.** Measure every bad case, then sort them by cause (for example 53 floating rocks: 15 from stacks pulling apart, 38 on bevelled edges). Fix each cause, not the symptom. Never guess at a cause.
- **Prove a cause by switching it off.** Turn the suspect off in a scratch copy and show that the problem goes. Only then call it the cause and change the code.
- **A new artefact on a type: switch the breakup off first.** On LG-093 Glacial the breakup alone made both the rim teeth (seeds 7 and 21) and the stepped scree cones; a breakup-off render would have shown it at once (Mike, 2026-11-28).
- **Place on cheap stand-ins, show the real meshes.** Scatter and stacking run on the Preview-level rocks (or the coarse space), and each Detail Level swaps in its own meshes. Placement is then the same at every level and costs no extra time.
- **Measure against main in the same run.** Before and after timings come from one session, on the same caves (the default one and Mike's review cave), at Preview and High.
- **Measure prototypes on seeds 0, 7 and 21 before the first board.** LG-093 Canyon's prototypes were measured on seed 0 only; seed 21's over-60 rise showed only after the build and cost a second build round (160, then 161) (Mike, 2026-11-29).
- **Probes edit node groups after the build.** The prebuilt library appends its own copies of sub-groups (KB Landscape Cut), so an edit made before the build changes a copy nobody uses: a 40-minute run measured nothing (LG-078).
- **Prototype a new field in numpy and measure its seams before building it in nodes.** LG-088's plane cells went into nodes first; neighbouring planes missed each other by 3-12 m on gullied ground (968 teeth).
- **A mask that turns a feature off where another takes over carries the same gates as the one taking over** (settings, Detail Level, sampling pass). LG-089's hold dropped the 9 m tilt and beds on steep rock, but the plane replacing them also needed Breakup, Erosion and the 22 m size drawn, so with Erosion 0 the ground lost both (code review, 0fab7e5).
- **When Mike accepts a result that misses a test, move the test's limit to the accepted value, not to the old failure,** so it still guards what he approved. LG-086 cp2a: T46 was first loosened to checkpoint 1's +23 teeth, which would have passed 46; the review set it to the accepted +11 (fe04e14).
- **When a checkpoint drops or changes a Done-when item, amend the Done when line in the same commit, naming who decided and why.** LG-077 cp2 left Badlands off with evidence but kept it in Done when; the review caught the mismatch (70d09ce).
- **Agents propose Done-when changes in the ticket Log and amend the line only after Mike says yes.** LG-080's agent rewrote the Mesa-apron line itself; it was reverted and reworded once Mike accepted (f6360ae).
- **A new test's limits sit at the measured values on the board Mike signs off, with any slack stated, not at loose floors.** LG-086 cp2b's T48 first wanted the upper third doubled and 3 more horns against a measured 4.3 times and 4; it would have missed a slide back (review, f891a8f).
- **Set limits from the unrounded measurement, not the board's rounded number.** c213 showed 2.6% over 60 but the value was 2.63%; a 2.6 limit would have failed the signed-off board (LG-093 Canyon, Mike, 2026-11-29).
- **Give Mike the exact test limit before he says yes.** On T50 Mike accepted "a new band" and the 33.8 deg upper limit was picked afterwards (LG-093 Mesa, 2026-12-13).
- **Probes save their data after the last setting change, never on the first call.** The engine-input dump saved the first erosion run, which happens before the seed switch, so every seed's dump held seed 0 (LG-093 Mesa, 2026-12-13).
- **A check tied to one site on one seed says so in its comment, with what would move it.** T55's scree foot reads transects at one seed 7 site; a Mesa layout change moves the site (LG-093 Mesa, 2026-12-13).
- **Commit every test edit before starting the full suite, so its result matches the branch.** LG-079 started the suite before T46's accepted +9 landed; T46 and T34 then needed separate reruns and there was no single clean suite (fa8f2df).
- **Measure on the area the artist sees.** Masks and stats come from the visible landscape, never from padded or hidden grids: LG-075's masks, measured with the erosion padding, left a deposit band along every edge.

## Python and files

- **Keep each file's line endings exactly.** Check the bytes before editing. `tests/run_tests.py` mixes CR CR LF lines; most others are CRLF. Edit with Python using `newline=''`, and insert the same ending the file already uses.
- **Don't write files with PowerShell here-strings.** They dropped the trailing newline and joined lines three times. Use Python.
- **Parse every edited `.py` before running Blender**: `python -c "import ast; ast.parse(open(p, encoding='latin1').read())"`.
- **Comments say why, in one line**, citing the decision or Mike's note (`# ... (Mike, LG-057)`). Never delete or shorten an existing comment you weren't asked to change.
- **Write the shortest complete change.** No options, wrappers or abstractions nobody asked for. Reuse the `_Tree` helpers (`t.node`, `t.math`, `t.smooth`, ...) and the patterns around the change.
- **Turn a feature off by deleting its code, not by feeding it a zero.** A 0.0 sent into a yes/no socket broke the cave build (LG-061 cp3), and dead nodes still cost build time.

## Blender and tests

- **One headless Blender at a time**, through `bash tests/blender.sh` (a shared lock across sessions and worktrees). Never call `blender.exe` directly. Never use Mike's open Blender. One render per process: batches crashed his open Blender through the GPU.
- **After stopping an agent mid-run, check for its orphaned headless Blender.** Kill it, clear the lock and restore `node_groups.blend` before the next build: stopping LG-093's agent left one running (Mike, 2026-11-28).
- **Every feature gets a test in `tests/run_tests.py`**, numbered `Tnn`, with a message that says what was wanted and what was found.
- **The whole suite passes before a commit to main.** Clear LG_ONLY and use LG_SUITE=full (the default). Use the [test modes](TEST_PLAN.md#test-modes-lg-100) for iteration. LG_ONLY=Tnn,... narrows a mode. Keep T30 and T41 in Landscape and add new standalone cave tests to CAVES (D213).
- **After a targeted fix, rerun only what it can reach.** The failed test plus the tests that touch the same code; the full suite runs again only when the fix lands in shared code (Mike, 2026-11-14: a full run takes about 40 minutes).
- **After changing a type's erosion settings, run T1 straight away.** The channel network answers those settings unpredictably: LG-092's Wall overrides put Badlands at 3.56% (limit 3.0), and nearby values moved it both ways (Mike, 2026-11-26).
- **A test of one stage turns the later stages off.** T42 measured erosion on the finished mesh, and LG-077's breakup broke it after the merge (LG-078).
- **A ticket's test checks its Done-when measure, not a stand-in.** T44 checked how fast the lift fell instead of counting teeth with the breakup on, so the teeth rising 12 -> 30 failed no test (LG-086).
- **Prove each new test check fails when its feature is removed.** T54's first version still passed with the sheer cliffs removed; building without them (over 60 2.04% against a 2.5% floor) proved the added check (Mike, 2026-11-29).
- **A check on something main already meets guards it; say so in the Log.** LG-093's hard-band check (68.1% of over-60 ground in the band) guards a Done-when line main already met (70.8%), so it is logged as a guard, not as a change (Mike, 2026-11-28).
- **Tests check the shape by position or attribute, never by point or face order.** Join and merge renumber geometry.

## Process

- **Work from a ticket** (`docs/TICKETS.md`). New ideas go to `PARKING.md`, not into the ticket in hand.
- **Side-lane work happens in its own git worktree** and gets `mattpocock-skills:code-review` before merge. Gates get `ponytail:ponytail-review`. Log every review in TICKETS.md.
- **Parallel lanes claim their test number and `GROUP_VERSION` in the ticket when they start.** Two side lanes both took T42 and 145 (LG-077, LG-078): a renumber and a library rebuild after the second merge. The second to merge still rebuilds `node_groups.blend` on main.
- **Scratch stays on the branch.** Probes, logs and scratch renders go in `docs/realism/<ticket>_scratch/`; merges to main are squashes that leave that folder out (LG-086 carried 12 MB).
- **Commit at each checkpoint.** Messages end with the Co-Authored-By line. After each merge Mike approves, the main session pushes `main` to `origin` (his merge OK covers the push; Mike, 2026-11-16). Never push branches, never force-push; subagents never push.
