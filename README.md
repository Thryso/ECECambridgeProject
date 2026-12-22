# Robot Navigation — completed Project 3

This repository implements and evaluates obstacle avoidance and path planning
for `MiniGrid-Dynamic-Obstacles-6x6-v0`. The final controller is pure PPO: every
network action is sent directly to MiniGrid, with no scripted controller,
action mask, or safety shield. The repository also includes the six original
starter tasks, three classical planners, held-out evaluation, route diagnostics,
PPO loss-history plots, acceptance tests, and a detailed report.

## Reproduce the project

All commands use the supplied Conda environment:

```bash
conda run --no-capture-output -n cadfs python verify.py
conda run --no-capture-output -n cadfs python starter_p3.py --check
conda run --no-capture-output -n cadfs python -m unittest -v
conda run --no-capture-output -n cadfs python robot_navigation.py all --steps 400000 --episodes 200
```

The full command trains one PPO policy with direct actions, evaluates it on
seeds 10,000–10,199 using the untouched environment reward, and writes
artifacts to `models/`, `results/`, and `figures/`.

## Folder guide

```text
ECECambridgeProject/
├── robot_navigation.py, starter_p3.py    active pipeline and coursework scaffold
├── build_report.py, verify.py, ...       report builder and checks
├── models/                               retained PPO checkpoint
├── results/                              formal metrics
│   └── optimization_trials/              non-promoted training trials
├── figures/                              report and presentation charts
├── deliverables/                         final report and presentation
├── docs/reference/                       supplied coursework brief
├── build/presentation/                   deck source and historical previews
├── qa/                                   current report and slide inspections
├── legacy_previous_version/              old models, results, reports, and QA
└── archive/                              separate original submission snapshot
```

Historical report drafts are grouped under `legacy_previous_version/reports/`;
older rendered report checks are under `legacy_previous_version/qa/`. The
standalone original submission package remains together in `archive/`.

`build_report.py` writes the report to `deliverables/` by default. Set
`ROBOT_REPORT_OUT` to choose another output path. The PowerPoint source is
`build/presentation/build_presentation.mjs`.

For a fast code-path check, use:

```bash
conda run --no-capture-output -n cadfs python robot_navigation.py check
conda run --no-capture-output -n cadfs python robot_navigation.py diagnose --model-name ppo_pure --episodes 200
```

## Design decisions

- `CompactGridExtractor` is a two-layer CNN sized for a 7×7 observation.
- Eight training environments use seeds beginning at 0; evaluation begins at
  seed 10,000.
- Reward shaping encodes goal completion, progress, time, collision, and
  timeout, but never prescribes or replaces an action.
- Evaluation always uses the raw MiniGrid reward.
- PPO actions are executed directly in both training and evaluation.
- Results are JSON, so every number in the report is traceable to code output.

The `task3_scripted` function remains only in `starter_p3.py` because it is one
of the supplied coursework scaffold tasks. The final training and evaluation
pipeline in `robot_navigation.py` never imports or calls it.

## Active files versus legacy experiments

The active `models/` directory contains only `ppo_pure.zip`. Top-level JSON
files in `results/` describe the final pure-PPO run, formal evaluation, stress
test, acceptance tests, planners, and software environment. Three non-promoted
efficiency trials and their complete loss histories are isolated under
`results/optimization_trials/`; their model checkpoints are archived under
`legacy_previous_version/models/efficiency_trials/`. Earlier raw-PPO, shielded-
PPO, and probe artifacts are also archived in `legacy_previous_version/`.

## Verified final result

On 200 held-out seeds, pure PPO achieved 200 successes, zero collisions, zero
timeouts, and 14.85 mean steps. A separate 1,000-seed stress run also achieved
1,000 successes with zero collisions and zero timeouts (13.916 mean steps).
The later 10-step objective was not reached: three audited candidates averaged
14.735, 14.835, and 14.765 steps. Because the best change was only 0.115 step
and the original model had the stronger 1,000-seed validation record, the
stable `ppo_pure.zip` checkpoint was retained.
