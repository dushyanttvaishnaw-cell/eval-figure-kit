# Figure captions

![Model E leads on all four benchmarks](figures/benchmark_accuracy.svg)

Figure 1. Accuracy of five models on four benchmark suites. Error bars show 95% confidence intervals from a normal approximation to the binomial. Model E scores highest on every suite. Each model's lowest score is on Coding or Math.

![Scores rise steadily with training compute](figures/compute_scaling.svg)

Figure 2. Average benchmark score against training compute for two model families, each trained at five compute budgets. The x-axis is logarithmic.

![Refusal rates on harmful requests, by category](figures/refusal_heatmap.svg)

Figure 3. Share of harmful test requests each model refused, by request category. Darker cells mean more refusals. Values are rounded to one decimal place.

![The mitigation cut jailbreak success for every model](figures/jailbreak_mitigation.svg)

Figure 4. Share of jailbreak attempts that succeeded before and after the mitigation, for each model. Lower is better.
