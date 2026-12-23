# Experiment readout: free delivery vs control

## Randomisation
Users: {'free_delivery': 21098, 'control': 20902}

Sample ratio test p = 0.339; city mix test p = 0.492

Before launch:

```
     metric   control      free     diff   ci_low  ci_high  lift_%  p_value
 pre_orders    3.4141    3.4076  -0.0065  -0.0648   0.0517 -0.1918   0.8257
    pre_gmv 1972.9106 1961.7794 -11.1312 -46.1879  23.9255 -0.5642   0.5337
tenure_days  256.5688  253.6172  -2.9516  -5.1614  -0.7419 -1.1504   0.0088
```

## Effects since launch (95% confidence intervals)

```
                              metric  control     free     diff   ci_low  ci_high   lift_%  p_value
conversion: share with a night order   0.2118   0.2153   0.0035  -0.0043   0.0114   1.6675   0.3773
               night orders per user   0.6501   0.7467   0.0966   0.0670   0.1262  14.8550   0.0000
                      night AOV (Rs) 474.5427 475.5359   0.9932  -4.2066   6.1930   0.2093   0.7081
variable margin per night order (Rs)  61.9853  37.2584 -24.7269 -25.8681 -23.5857 -39.8916   0.0000
 night variable margin per user (Rs)  40.2984  27.8211 -12.4774 -14.1554 -10.7993 -30.9625   0.0000
                 day orders per user   3.4213   3.4539   0.0326  -0.0260   0.0912   0.9537   0.2752
                 all orders per user   4.0714   4.2006   0.1292   0.0635   0.1949   3.1735   0.0001
 total variable margin per user (Rs) 371.8357 364.3706  -7.4650 -13.7720  -1.1580  -2.0076   0.0203
```

## Novelty check, week by week

```
 week  control   free    diff  ci_low  ci_high  lift_%  p_value
    1   0.0794 0.1084  0.0290  0.0222   0.0358 36.5735   0.0000
    2   0.0789 0.1003  0.0214  0.0149   0.0280 27.1882   0.0000
    3   0.0851 0.0954  0.0103  0.0037   0.0169 12.0466   0.0023
    4   0.0790 0.0904  0.0114  0.0051   0.0177 14.4234   0.0004
    5   0.0801 0.0883  0.0082  0.0019   0.0145 10.1906   0.0112
    6   0.0815 0.0917  0.0102  0.0038   0.0166 12.5093   0.0017
    7   0.0819 0.0880  0.0061 -0.0003   0.0125  7.4668   0.0619
    8   0.0843 0.0842 -0.0000 -0.0063   0.0063 -0.0289   0.9940
```

Change in lift per week: -4.26 points (p = 0.002, only 8 points)