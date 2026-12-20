# Architecture decision records

Every change needs a substantive record in the same commit, including experiments, infrastructure and planning. Use the [template](TEMPLATE.md) and the next four-digit number. For a changed decision, add a successor linking the earlier record. For results append a dated section. Preserve the alternatives, evidence and limitations.

[Records 0001–0051](https://github.com/micksoudant/rillasm/tree/262e0f9f96c831b763e1b1e88ea1d4e4d518809a/docs/adr) are preserved with the prototype. Numbering continues here.

| Record | Decision | Status |
|---|---|---|
| [ADR-0052](0052-clean-slate.md) | Start RillASM 2.0 as a standalone agent language | Accepted |
| [ADR-0053](0053-basic-efficiency.md) | Measure basic 2.0 optimization opportunities separately | Accepted |
| [ADR-0054](0054-compiler-experiments-and-peer-baseline.md) | Fix input and literal checks, simplify unsigned expressions and measure peer performance | Accepted |
| [ADR-0055](0055-widening-sums.md) | Widen unsigned inputs before arithmetic and accumulate across stream blocks | Accepted |
| [ADR-0056](0056-high-bit-reduction.md) | Lower byte high-bit sums to SSE2 shifts and masks | Accepted |
| [ADR-0057](0057-grouped-widths.md) | Evaluate agent cost of grouped unsigned widths before adoption | Rejected |
| [ADR-0058](0058-width-teaching.md) | Separate shorter instructions from grouped width syntax on new briefs | Accepted |
| [ADR-0059](0059-uniform-widths.md) | Test one numeric suffix on grouped and named unsigned declarations | Rejected |
| [ADR-0060](0060-example-guide.md) | Evaluate a single example-based teaching form on a final holdout | Accepted |
| [ADR-0061](0061-expression-edits.md) | Support compiler-checked expression edits with fixed signatures | Accepted |
| [ADR-0062](0062-extrema.md) | Recognize unsigned min and max and remove redundant clamps | Accepted |
| [ADR-0063](0063-build-startup.md) | Stage builds with fewer imports and prepare checked bytecode on request | Accepted |
| [ADR-0064](0064-byte-energy.md) | Reduce byte squares directly on SSE2 and opt-in AVX2 | Accepted |
| [ADR-0065](0065-adversarial-review.md) | Preserve the base grammar and prioritize independent lowering and realistic edits | Accepted |
| [ADR-0066](0066-pirate-crew.md) | Schedule the pirate crew game after the next release | Accepted |
| [ADR-0067](0067-alpha-mixed.md) | Release 2.0.0-alpha.1 with independent backend selection | Accepted |
| [ADR-0068](0068-playable-voyage.md) | Add tactical ship combat, learned sea magic and a game-driven compiler experiment | Accepted |
| [ADR-0069](0069-native-first.md) | Prioritize the game compiler, native Linux and a shareable second edition | Accepted |
| [ADR-0070](0070-game-libraries.md) | Release alpha 2 for native and WebAssembly game integration | Accepted |
| [ADR-0071](0071-independent-game.md) | Evaluate a skill-only game builder on the released compiler | Accepted |
| [ADR-0072](0072-inline.md) | Specialize fixed counts with optional inline C11 definitions | Accepted |
| [ADR-0073](0073-first-voyage.md) | Publish the independent first voyage and preserve the turn-based control | Accepted |
| [ADR-0074](0074-live-helm.md) | Ship live sailing and test the watercolor mixer | Accepted |
| [ADR-0075](0075-row-workers.md) | Parallelize native sky and paper rendering | Accepted |
| [ADR-0076](0076-applications.md) | Compile stateful applications alongside kernels | Accepted |
| [ADR-0077](0077-archipolia.md) | Make landfall at the heart of Archipolia | Accepted |
| [ADR-0078](0078-faster-checks.md) | Avoid discarded machine code during application checks | Accepted |
| [ADR-0079](0079-application-iteration.md) | Improve application iteration and test baseline SSE2 extrema | Accepted |
| [ADR-0080](0080-paired-targets.md) | Build two targets together and preserve direct kernels through identity operations | Accepted |
| [ADR-0081](0081-frontend-and-lanes.md) | Reduce literal parsing costs, check record members and simplify unsigned lanes | Accepted |
| [ADR-0082](0082-ordered-calls.md) | Sequence direct calls and require agent trials for language improvements | Accepted |
| [ADR-0083](0083-callback-order.md) | Capture typed callbacks before arguments and design forward | Accepted |
| [ADR-0084](0084-byte-distance.md) | Prove byte distances and route stream tasks to a smaller guide | Accepted |
| [ADR-0085](0085-native-authoring.md) | Shorten native author instructions and defer unused compiler imports | Accepted |
| [ADR-0086](0086-stable-core.md) | Preserve the 2.x core and publish the first stable 2.0 release | Accepted |
| [ADR-0087](0087-outreach.md) | Preserve the public version history and measure first-use costs alongside outreach | Accepted |
| [ADR-0088](0088-release-gates.md) | Gate 2.1 through 2.4 on matched trials, correctness, native installation and application evidence | Accepted |
| [ADR-0089](0089-build-profile.md) | Profile Python and GCC and test process reuse across real edits | Accepted |
| [ADR-0090](0090-batch-client.md) | Offer a sequential Python batch caller and release 2.1 after archive validation | Accepted |
| [ADR-0091](0091-human-review.md) | Make compiler source human-first and investigate deterministic program views | Accepted |
| [ADR-0092](0092-installation.md) | Prepare a relocatable Linux installation and separate host evidence | Accepted |
| [ADR-0093](0093-byte-review.md) | Evaluate simplified byte expressions in Rust for offline review and exact comparisons | Accepted |
| [ADR-0094](0094-visual-review.md) | Explain byte programs with linked diagrams and exact examples | Accepted |
| [ADR-0095](0095-review-tools.md) | Test six review tools against byte programs and a native application | Accepted |
| [ADR-0096](0096-roleplay.md) | Role-play a human release review in the application explorer | Accepted |
| [ADR-0097](0097-interface-repair.md) | Show the expected kernel declaration when a fixed interface changes | Accepted |
