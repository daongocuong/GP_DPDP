# Adaptive F4 results
Completed Train/Test pairs: 10/10

## I03

| Metric | Mean | Median | Sample SD | Worst |
|---|---:|---:|---:|---:|
| train_J0 | 71.5360 | 71.0600 | 4.8521 | 79.3400 |
| train_mean_J | 71.5533 | 68.7533 | 5.5815 | 80.6267 |
| test_J | 40.2720 | 37.7000 | 5.0950 | 47.2200 |
| f4_train_J0 | 63.4640 | 63.0400 | 1.2859 | 64.9600 |
| full_train_J0 | 68.9920 | 66.4800 | 6.7316 | 80.8800 |
| f4_test_J | 11861.8200 | 6735.4000 | 18567.5203 | 44405.1000 |
| full_test_J | 1693.0733 | 42.5400 | 3695.2679 | 8303.3667 |
| vnsme_test_J | 36.0200 | 36.0200 | 0.0000 | 36.0200 |

Zero delay: 5/5.

- f4: 5 improved, 0 worse, 0 tied, 5 matched.
- full: 3 improved, 2 worse, 0 tied, 5 matched.
- vnsme: 0 improved, 5 worse, 0 tied, 5 matched.
- Within 1.5× F4 wall time: 5/5.

Seeds with the lowest available F4 Test J that Adaptive worsens (and any other regressions):


## I10

| Metric | Mean | Median | Sample SD | Worst |
|---|---:|---:|---:|---:|
| train_J0 | 139568.1098 | 137523.3044 | 15923.8665 | 164515.9311 |
| train_mean_J | 127756.2507 | 134858.4178 | 16287.0984 | 142159.6548 |
| test_J | 9929.5244 | 9349.0867 | 7625.0255 | 20176.8244 |
| f4_train_J0 | 115956.9884 | 110897.9200 | 33938.0341 | 166687.6133 |
| full_train_J0 | 137180.0062 | 127205.4733 | 30244.4729 | 189635.7289 |
| f4_test_J | 10359.5671 | 8636.4267 | 11525.3721 | 27823.5000 |
| full_test_J | 6281.8538 | 6261.7511 | 4675.2044 | 12965.4911 |
| vnsme_test_J | 48.4000 | 48.4000 | 0.0000 | 48.4000 |

Zero delay: 1/5.

- f4: 2 improved, 3 worse, 0 tied, 5 matched.
- full: 2 improved, 3 worse, 0 tied, 5 matched.
- vnsme: 0 improved, 5 worse, 0 tied, 5 matched.
- Within 1.5× F4 wall time: 5/5.

Seeds with the lowest available F4 Test J that Adaptive worsens (and any other regressions):

- Seed 42: F4 Test J 50.6400, Adaptive 6159.3711, delta +6108.7311. Adaptive: 2 late, 2191.0 s, 366.3 km.
- Seed 46: F4 Test J 489.8911, Adaptive 9349.0867, delta +8859.1956. Adaptive: 3 late, 3336.0 s, 412.1 km.
- Seed 43: F4 Test J 8636.4267, Adaptive 20176.8244, delta +11540.3978. Adaptive: 2 late, 7234.0 s, 411.9 km.
