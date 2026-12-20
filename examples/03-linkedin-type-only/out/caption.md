Your CI is slower than you think, and most of the slowness isn't your tests.

We timed 4,812 pipelines in 2026 for the State of CI report. The median one takes 14 min 06 s from push to green, and 38% of that is spent waiting for a runner, not running anything.

Two fixes that showed up again and again:
→ A warm dependency cache saved 6 minutes on average.
→ Teams that split their test suite ran 2.7x faster.

Read the full report: shipwright.dev/ci-2026

#CI #DevOps #EngineeringManagement #DeveloperProductivity

---

Alt text, one line per slide:

1. "Your CI is slower than you think" in large type on a dark background, above an orange time ruler with one tick per minute that runs off the right edge. Caption: "We timed 4,812 pipelines in 2026."
2. "14 min 06 s" in huge digits above a black ruler that spans the full slide, one tick per minute. Caption: "Median pipeline, push to green."
3. "38%" in orange above the same ruler, with its first 38% hatched in orange. Caption: "of that is waiting for a runner, not running."
4. "6 min saved" in blue. A six-minute section of the ruler is outlined as missing and the blue piece falls away below it. Caption: "Average win from a warm dependency cache."
5. "2.7x faster": the full-length ruler, with three short blue lanes running in parallel underneath, each about a third of its length. Caption: "Teams that split their test suite."
6. "Read the full report" in black on orange above a full ruler, with the link shipwright.dev/ci-2026.
