# Adaptive F4 results
Completed Train/Test pairs: 25/25

F4 = r04 depth-matched crossover + mixed mutation. See [baseline audit](BASELINE_AUDIT.md) for paired costs and historical M10.

## I02

| Metric | Mean | Median | Sample SD | Worst |
|---|---:|---:|---:|---:|
| train_J0 | 81.6560 | 81.9800 | 1.9392 | 83.5000 |
| train_mean_J | 78.4413 | 77.8600 | 2.5900 | 81.7000 |
| test_J | 27.3760 | 27.0800 | 1.9945 | 30.8000 |
| f4_train_J0 | 79.5440 | 79.0000 | 1.2167 | 80.9200 |
| f4_test_J | 415.6342 | 28.2000 | 864.6927 | 1962.4311 |

Zero delay: 5/5.

- f4: 2 improved, 3 worse, 0 tied, 5 matched.
- full: 0 improved, 0 worse, 0 tied, 0 matched.
- vnsme: 0 improved, 0 worse, 0 tied, 0 matched.
- Within 1.5× F4 wall time: 5/5.

Seeds with the lowest available F4 Test J that Adaptive worsens (and any other regressions):

- Seed 43: F4 Test J 26.1600, Adaptive 27.0800, delta +0.9200. Adaptive: 0 late, 0 s, 135.4 km.
- Seed 44: F4 Test J 26.5800, Adaptive 27.0800, delta +0.5000. Adaptive: 0 late, 0 s, 135.4 km.
- Seed 46: F4 Test J 28.2000, Adaptive 30.8000, delta +2.6000. Adaptive: 0 late, 0 s, 154.0 km.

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


## I08

| Metric | Mean | Median | Sample SD | Worst |
|---|---:|---:|---:|---:|
| train_J0 | 57.0040 | 58.5400 | 4.1213 | 62.1800 |
| train_mean_J | 58.3253 | 59.8933 | 2.9848 | 60.8600 |
| test_J | 2200.1271 | 562.4156 | 3130.1865 | 7331.6022 |
| f4_train_J0 | 55.3840 | 57.0800 | 3.9129 | 58.9600 |
| f4_test_J | 3570.0804 | 2965.2356 | 4028.1250 | 9653.8956 |

Zero delay: 2/5.

- f4: 4 improved, 1 worse, 0 tied, 5 matched.
- full: 0 improved, 0 worse, 0 tied, 0 matched.
- vnsme: 0 improved, 0 worse, 0 tied, 0 matched.
- Within 1.5× F4 wall time: 5/5.

Seeds with the lowest available F4 Test J that Adaptive worsens (and any other regressions):

- Seed 46: F4 Test J 2965.2356, Adaptive 7331.6022, delta +4366.3667. Adaptive: 2 late, 2627.0 s, 171.9 km.

## I09

| Metric | Mean | Median | Sample SD | Worst |
|---|---:|---:|---:|---:|
| train_J0 | 150.2840 | 149.8200 | 8.1515 | 163.6600 |
| train_mean_J | 1930.3327 | 1609.0607 | 1427.3999 | 4036.7104 |
| test_J | 1238.7684 | 71.3600 | 1958.3900 | 4573.5200 |
| f4_train_J0 | 922.3276 | 729.9889 | 916.1284 | 2452.2667 |
| f4_test_J | 1472.8938 | 159.5822 | 1924.5882 | 4024.4378 |
| vnsme_test_J | 29.5600 | 29.5600 | 0.0000 | 29.5600 |

Zero delay: 3/5.

- f4: 3 improved, 2 worse, 0 tied, 5 matched.
- full: 0 improved, 0 worse, 0 tied, 0 matched.
- vnsme: 0 improved, 5 worse, 0 tied, 5 matched.
- Within 1.5× F4 wall time: 4/5.

Seeds with the lowest available F4 Test J that Adaptive worsens (and any other regressions):

- Seed 43: F4 Test J 55.8000, Adaptive 1444.3822, delta +1388.5822. Adaptive: 1 late, 503.0 s, 235.8 km.
- Seed 42: F4 Test J 159.5822, Adaptive 4573.5200, delta +4413.9378. Adaptive: 1 late, 1629.0 s, 242.6 km.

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
