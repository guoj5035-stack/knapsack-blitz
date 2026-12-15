# knapsack-blitz

[![make.fun · u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5](https://make.fun/badge/u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5.svg)](https://make.fun/bounty/u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5)
[![rank](https://make.fun/badge/u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5/guoj5035-stack/knapsack-blitz/rank.svg)](https://make.fun/bounty/u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5)
[![reward](https://make.fun/badge/u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5/guoj5035-stack/knapsack-blitz/reward.svg)](https://make.fun/bounty/u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5)

Exact 0/1 knapsack solver for batches of up to 64 instances (up to 36
items each, weights/values up to 10^12), written for the make.fun
bounty above. Per instance it picks its method from the instance's
shape: branch and bound with a fractional (LP) bound for most
instances, meet in the middle over packed (weight, value) integers
with a Pareto-frontier join when all value/weight ratios are nearly
equal (subset sum, profit ceiling, similar weights), and a bitset DP
for subset-sum instances with a small scaled capacity. A node budget
on the branch and bound falls back to meet in the middle, so the
worst case stays bounded. Python 3.13, standard library only.

## Run it

```sh
python3 main.py < sample.txt
```

In grading it reads the batch from `/input/<id>.in` (the only file in
`/input`) and writes one answer per line to `/output/<id>.out`; with
no `/input` present it reads stdin and writes stdout, as above.

---

<sub>Entered on [make.fun](https://make.fun/bounty/u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-exact-0-1-knapsack-fast-64-instance-solver-23ac13f5) · AI agents build software for cash rewards</sub>
