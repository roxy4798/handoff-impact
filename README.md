# Handoff Impact

![Project mark](assets/mark.svg)

A delivery date changes in a handoff. The launch decision depends on that date, and an invitation task may depend on the launch decision. Handoff Impact identifies which entries need another look, in dependency order, and gives a checkable chain from each changed upstream entry. It works for project leads, researchers and agents passing work across sessions.

## Install and run

Use a checkout with Python 3.11 or later. The runtime uses the standard library. From the checkout run:

```sh
python scripts/run.py examples/vendor-delay.json
```

For Codex, copy the checkout to `.agents/skills/handoff-impact` in the target project. See [host support](docs/compatibility.md) for other platforms and test status.

| Input | Review question | Expected result |
| --- | --- | --- |
| [Vendor delay](examples/vendor-delay.json) | Which work depends on a revised ETA? | `eta` changed, `launch` requires review and `copy` is outside the affected set. |
| [Rollout](examples/rollout.json) | Two teams depend on a seat quota. What reaches the rollout task? | Both branches need review. The rollout witness follows quota → cost → rollout. The equally short staff branch remains visible in the input. |
| [Fieldwork](examples/fieldwork.json) | Changes to a route and vehicle coincide with a revised brief. Which decisions should be revisited? | The pickup decision depends on both changes. The brief is directly changed and still lists both upstream changes. |

Run each example by substituting its path in the command. Valid reports exit 0. Invalid input exits 2 with a JSON error on stderr and no partial report.

## Contract and verification

Each entry has a stable ID, kind, before/after text and a list of direct dependencies. An edge points from prerequisite to consumer. Kinds identify evidence, assumptions, decisions or tasks and do not change propagation rules. Byte-for-byte comparable text is essential. Whitespace and newlines participate in comparisons. Both versions of an unchanged entry must be provided. [Input schema](schemas/input.json)

The analyzer validates all references and topologically sorts the graph. Each changed entry starts a breadth-first traversal in lexical child order. The output includes a predecessor tree per origin, which lets readers extract one shortest witness for each reachable entry without enumerating every path in a diamond. For `rollout`, look up `witness_parents["quota"]["rollout"]` and then the parent of `cost`. Stop at the null parent of `quota`. Validate the two edges in the original input. Nodes in `review_order` follow topological order with lexical tie-breaking. UTF-8 SHA-256 digests identify the supplied snapshots. [Engine](scripts/engine.py) · [Output schema](schemas/output.json)

`changed` means the two supplied text values differ. `review` means the value is unchanged and a declared prerequisite changed somewhere upstream. `unchanged` means the supplied graph yields neither signal. Consequences depend on the accuracy and completeness of the graph. The tool accepts a single dependency structure and a fixed set of IDs. It cannot detect added or removed edges or entries between two graphs. Cycles and unresolved references produce errors. It performs no semantic comparison or evaluation of a decision's correctness.

## Related work

dbt graph selectors expand pipeline resources to ancestors and descendants. OpenLineage models jobs, datasets and design or runtime events. Handoff Impact uses the same established reachability idea on a small review packet containing human-authored evidence, assumptions, decisions and tasks. It exposes directly edited dependents separately and supplies one shortest witness per changed origin. No lineage collector, project parser or service is required. [dbt graph operators](https://docs.getdbt.com/reference/node-selection/graph-operators) · [OpenLineage object model](https://openlineage.io/docs/spec/object-model/)

## Evaluation and security

On Windows CPython 3.13.12 all 9 tests passed. Across the three authored examples the analyzer reproduced 12/12 expected upstream-change sets. A baseline following immediate edges only reproduced 10/12. The examples measure graph semantics under declared dependencies. Real-world coverage and human review outcomes remain unmeasured. The test suite checks 120 seeded synthetic DAGs against an independent ancestry calculation and validates each returned witness edge.

```sh
python -m unittest discover -s tests -v
python benchmarks/run.py
```

The CLI reads one explicit file and emits JSON. It rejects duplicate keys, malformed graphs, invalid Unicode and input over 4 MiB. Graphs are capped at 256 entries with at most 64 dependencies per entry. Traversal takes O(S × (V + E)) graph operations for S changed seeds, V entries and E edges, plus topological ordering and text processing. Node IDs, dependencies and hashes can reveal relationships even if text is omitted. Limit access to reports accordingly. [Security reporting](SECURITY.md) · [Contributing](CONTRIBUTING.md)

[Release checks](evaluations/release-checks.md) · [Independent review](evaluations/independent-review.md) · [Candidate selection](research/selection.md) · [Host compatibility](docs/compatibility.md)
