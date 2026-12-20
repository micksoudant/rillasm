# What would make the reviewer useful?

Baseline ae9010c has a one-byte walkthrough, the simplified graph and a two-source comparison. The compiler separately provides context queries and assembly. Keep the new views experimental until the [human trial](../../docs/review/README.md#next-human-review-trial). The following are engineering gates, independent of reader speed.

| Reader question | Evidence required before adding the view |
|---|---|
| What does the game depend on? | Find both paint → tick and paint → render, the reverse references and the rules beneath loadTest. Compare with compiler context queries. Separate static references from observed calls. |
| How did this result arise? | Step through a selected branch in both directions. Exclude the other branch. Preserve the final value. |
| Which bytes changed? | Reconstruct the exact separate output buffer or wrapping sum and check against a native program for fixed examples including empty and tail lengths. Distinguish logical state from hardware accesses. |
| Did simplification preserve behavior? | Recover both sides from the same source, check every byte and catch a deliberately wrong boundary. Distinguish parser normalization from later rewrites. |
| Which instructions belong to this line? | Require identical executable text between the regular and debug build, a line record for the known loop and a visible unknown state for missing attribution. Refuse mismatched text. |
| Where does native time go? | Check three independent rule oracles before timing, rotate execution order, show raw samples, medians and ranges. Label the unit and workload. Never infer time from instruction count. |

A failed check blocks its feature. No human or language performance claim follows from these checks. Preserve the default compiler and keep native execution restricted to reviewed fixtures in a separate explicit experiment.
