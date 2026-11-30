# Distribution-deficit survey across domains (2026-11-29; descriptive, not pre-registered)
Source: ls9/pain.py on the evaluation windows used in LS9a/b/c (steps 337-768 of a 768 chained rollout; spread = std(pred)/std(truth), psd = mean |log10 power ratio| (Welch, clipped at 4), marg = mean |sorted pred - sorted truth| in context-sd units; geometric/arithmetic means over windows, not series-level). Context replay = last 432 context values placed in the forecast tail: a yardstick for 'right distribution if the series were stationary', not a forecast.

| dataset       | arm                        |   spread |   psd |   marg |   mae |
|:--------------|:---------------------------|---------:|------:|-------:|------:|
| chaotic(test) | Panda                      |    0.057 | 2.08  |  0.71  | 0.726 |
| chaotic(test) | Seasonal mean              |    0.514 | 1.25  |  0.407 | 0.923 |
| chaotic(test) | Context replay (yardstick) |    1.001 | 0.173 |  0.102 | 0.895 |
| ETTh1         | Panda                      |    0.097 | 3.211 |  0.9   | 0.862 |
| ETTh1         | Seasonal mean              |    0.634 | 1.519 |  0.595 | 0.765 |
| ETTh1         | Context replay (yardstick) |    1.013 | 0.296 |  0.531 | 0.89  |
| ETTh1         | Rollout net                |    0.412 | 2.058 |  0.646 | 0.725 |
| ETTh2         | Panda                      |    0.069 | 3.398 |  1.274 | 1.163 |
| ETTh2         | Seasonal mean              |    0.446 | 1.604 |  1.135 | 1.152 |
| ETTh2         | Context replay (yardstick) |    0.884 | 0.314 |  1.033 | 1.259 |
| ETTh2         | Rollout net                |    0.26  | 2.27  |  1.158 | 1.106 |
| ETTm1         | Panda                      |    0.146 | 3.041 |  0.841 | 0.906 |
| ETTm1         | Seasonal mean              |    0.603 | 0.947 |  0.716 | 0.83  |
| ETTm1         | Context replay (yardstick) |    1.107 | 0.384 |  0.566 | 0.874 |
| ETTm1         | Rollout net                |    0.413 | 2.048 |  0.699 | 0.747 |
| ETTm2         | Panda                      |    0.109 | 3.18  |  1.084 | 0.996 |
| ETTm2         | Seasonal mean              |    0.319 | 1.34  |  0.947 | 0.946 |
| ETTm2         | Context replay (yardstick) |    1.096 | 0.546 |  0.969 | 1.079 |
| ETTm2         | Rollout net                |    0.301 | 2.224 |  1.007 | 0.908 |
| weather       | Panda                      |    0.163 | 2.245 |  1.278 | 1.25  |
| weather       | Seasonal mean              |    0.178 | 1.343 |  1.2   | 1.177 |
| weather       | Context replay (yardstick) |    0.831 | 0.611 |  1.072 | 1.328 |
| weather       | Rollout net                |    0.332 | 1.701 |  1.195 | 1.14  |
| electricity   | Panda                      |    0.187 | 2.553 |  0.751 | 0.724 |
| electricity   | Seasonal mean              |    0.838 | 1.306 |  0.372 | 0.462 |
| electricity   | Context replay (yardstick) |    1.003 | 0.292 |  0.407 | 0.624 |
| traffic       | Panda                      |    0.243 | 2.674 |  0.568 | 0.58  |
| traffic       | Seasonal mean              |    0.833 | 1.468 |  0.243 | 0.409 |
| traffic       | Context replay (yardstick) |    0.995 | 0.339 |  0.125 | 0.501 |
| solar         | Panda                      |    0.426 | 1.697 |  0.489 | 0.606 |
| solar         | Seasonal mean              |    0.988 | 0.562 |  0.241 | 0.291 |
| solar         | Context replay (yardstick) |    1.116 | 0.501 |  0.205 | 0.835 |
| exchange      | Panda                      |    0.163 | 2.842 |  4.432 | 3.52  |
| exchange      | Seasonal mean              |    0.116 | 1.821 |  4.447 | 3.527 |
| exchange      | Context replay (yardstick) |    0.906 | 0.43  |  4.523 | 3.584 |

Observations: Panda spread ratio 0.06-0.43 on all 10 evaluation sets; psd 1.7-3.4 vs 0.17-0.61 for the replay yardstick; the seasonal mean has higher spread (0.18-0.99) but psd 0.56-1.8. Rollout net spread 0.26-0.41 (ETT/weather). marg: replay is better than Panda on stationary-looking sets (electricity 0.41 vs 0.75, traffic 0.13 vs 0.57, solar 0.21 vs 0.49, chaotic 0.10 vs 0.71) but not on ETTh2 / weather / exchange (level shifts dominate).
Caveats: psd saturates for near-zero-power high frequencies (smooth forecasts); spread collapse is MAE-rational (conditional mean); no downstream task measured; windows overlap; yardstick is invalid for non-stationary series.
