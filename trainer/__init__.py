"""trainer -- a YAML-driven training / backtest framework (research only).

It reads a frozen policy (policy.json, policy_v4.json, ...) as the starting point, evaluates it on the time windows
defined in a YAML experiment file, scores each candidate with an objective (plus optional constraints), and searches
the parameter space with a full grid or a coordinate (one step at a time) search. It writes result tables and the
best policy found to an output folder. It never modifies policy.json or policy_v4.json. Usage::

    python3 -m trainer params                                        # list every policy parameter, its meaning and current values
    python3 -m trainer show configs/experiments/v4_cap_grid.yaml     # print the merged config (after `extends`) and check it
    python3 -m trainer eval configs/experiments/compare_current.yaml # evaluate the `compare` policies only, no search
    python3 -m trainer run  configs/experiments/v4_cap_grid.yaml --workers 4

Modules: config (read and merge YAML) · schema (parameter reference and config checks) · params (read/write parameters
by dotted path, expand search options) · data (prices) · evaluate (simulate one policy on one window, compute metrics) ·
objective (score and constraints) · search (grid / coordinate search, cached, optionally parallel) · output (result files)
· cli (command line)."""
