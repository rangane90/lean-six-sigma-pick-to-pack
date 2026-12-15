# Lean Six Sigma: Order Picking, Rerouted

Companion to [Warehouse Workforce Planning](https://rangane90.github.io/rangane90/workforce/warehouse-case/). The [interactive demo](https://rangane90.github.io/rangane90/lean/warehouse-case/) uses the same wave IDs. The original fictional **Pick-to-Pack** project remains separate.

This exploratory Lean case asks whether changing a wave’s stop order could reduce **modeled** movement. It does not claim that anyone used the proposed routes or measured savings. The shared input uses published warehouse order records and author-generated picking waves; it contains no pick start/end, packing handoff, realized throughput, roster, or measured traveling time.

## Method

- **Define:** Compare workload-preserving changes in stop sequencing only.
- **Measure:** Keep one stop per distinct mapped storage location within each wave, in order of first appearance in the published file. Reconcile mapped stop units with the common warehouse data export. Keep unmapped units in workload totals and disclose coverage.
- **Analyze:** Measure closed straight-line XY path length in source coordinate units from an **assumed** shared anchor at the minimum mapped X and Y in the snapshot. Source row order is an illustrative benchmark, not an observed picker route. Compare only waves with at least two mapped locations and identical stops under both policies.
- **Improve (simulation):** Choose nearest unvisited location, breaking ties by source order, then return to the origin. Retain the benchmark when the candidate is not shorter. No claim of global optimality.
- **Control design:** Check stop/quantity conservation and document changes in mapping coverage. Before using a result operationally, validate the true depot, aisle topology, vertical movement, pick times, and safe operating constraints in a pilot. Keep geography and work assignments separate from any individual performance assessment.

## Results on the published snapshot

- 191,583 of 215,192 planned units (89.0%) attach to mapped locations.
- 8,668 of 9,784 source order waves contain at least two distinct mapped stops; 7,105 show a shorter modeled proxy.
- Total modeled XY distance over eligible waves changes from 24,208,116.7 to 19,838,681.7 source coordinate units, or 18.05% lower than the row-order benchmark. The common anchor for this snapshot is (86, 540). The benchmark is retained in the remaining waves. This optimistic comparison does not imply actual travel, labor, cycle-time, or cost savings.

## Reproduce

Use the audited shared `waves.json` from the [Workforce repository’s shared import guide](https://github.com/rangane90/warehouse-workforce-planning/blob/main/real_data/REPRODUCE.md), prepared from the published CSVs. With Python 3 (standard library only):

```bash
python3 -m unittest discover -s real_data -v
python3 real_data/analyze.py path/to/waves.json /tmp/lean-case.html --ids path/to/demo_waves.json
```

Omit `--ids` for a deterministic 100-wave local illustration sample; either way summary KPIs use every wave in the snapshot. Use the shared published shortlist for reciprocal deep links. Local sample links open the companion’s collection instead of pointing to an unavailable wave. Open the generated HTML directly or serve it over HTTP. It has no network dependencies for analysis or rendering; external links open the companion cases and data source.

Source: Rodrigo Furlan de Assis, **Order Picking Dataset from a Warehouse of a Footwear Manufacturing Company**, Mendeley Data v1 (2024), [DOI 10.17632/pf2w725pw3.1](https://data.mendeley.com/datasets/pf2w725pw3/1), CC BY 4.0. Portions of the data were anonymized or randomized by the authors. The aggregation and route model are changes introduced by this portfolio case.
