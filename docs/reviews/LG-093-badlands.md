# LG-093 Badlands branch review

2026-12-24, mattpocock-skills:code-review, main f74abfd through 60ef6aa. Separate standards and specification reviews. Mike approved c263 to c265, including Wall regeneration.

## Standards

1. The Wall pass normalizes against the padded field. Check hidden extrema against the visible area (CODING, measure on visible ground). Routing needs upstream cells outside the edge. A separate visible-extrema trial changed seed 21 by up to 1.756 m. Keep the approved solver range. The visible-only trial gave 34.735155% at seed 0, above the approved 34.70% maximum. Measure acceptance on visible geometry only.
2. T58 exercises synthetic erosion. The ticket also needs the finished Wall flat share (CODING, check the Done-when measure).
3. The synthetic check asks for a 50% decrease where 60.4% was observed. Document the 10.4 percentage points of slack. This is a guard against losing most of the smoothing on a discrete step.
4. Several T57 and T58 errors lack the actual value (CODING, expected and observed results).
5. c247 preceded the additional seed comparisons. Three seeds were checked before integration. Use three seeds from the first study next time.
6. Several new comments span lines or omit a decision reference (CODING, one-line reasons).
7. Possible duplication in the two nearest-site queries and the mound tilt terms. Defer factoring to avoid changing the existing Mounds node graph during sign-off.
8. Similar neighbor traversal in carve_floors and badlands_wall. Keep separate because one uses an infinite border with fixed rise and the other extends edge heights with spatially varying rise.

Resolved in 0842ce8 following approval. The 50% step check allows variation from discrete sampling and protects against losing most of the measured reduction. Updated T57 and T58 diagnostics and code comments. The approved node graph and erosion behavior are unchanged.

## Spec

1. LG-093 Done when calls for the approved board measurement in a test. Resolved in 0842ce8. T52 measures the finished Wall before switching rills off. The new check rejected the original Wall (40.276623%) and accepted c263 (34.665942%), including reversed vertex order.
2. The pediment check isolates rills. Compare total low-slope roughness too. Recorded in the ticket after review.
3. Single switch timings are insufficient for TEST_PLAN performance checks. Repeated fresh builds and cached evaluations against main three times per case. See the ticket for results.

No scope creep or incorrect user-facing behavior identified. D221 covers Clustered Mounds.

Eight standards findings including two judgment calls, with visible-area normalization and missing flat-share coverage the main risks. Three spec findings, led by missing flat-share coverage.
