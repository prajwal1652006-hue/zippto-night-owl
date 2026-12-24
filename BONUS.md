# Bonus analysis

## Do night users order more during the day?

Day orders per customer, 8 weeks before and after launch:

```
             before  after  change  customers
group                                        
night users   3.454  3.439  -0.015       8968
others        3.399  3.437   0.038      33032
```

Difference in change (night users minus others): -0.053 orders (95% CI -0.114 to +0.008).

This is not proof of cause. Night users chose to order at night, and they are picked using their behaviour after launch.

## 4-week night demand forecast (delivered orders)

Method: average of the last 4 weeks for each city and weekday.

| Week | Bengaluru | Gurugram | Hyderabad | Mumbai | Total |
|---|---|---|---|---|---|
| week of 23 Nov | 1211 (±8%) | 642 (±4%) | 613 (±7%) | 1104 (±3%) | 3570 |
| week of 30 Nov | 1211 (±8%) | 642 (±4%) | 613 (±7%) | 1104 (±3%) | 3570 |
| week of 07 Dec | 1211 (±8%) | 642 (±4%) | 613 (±7%) | 1104 (±3%) | 3570 |
| week of 14 Dec | 1211 (±8%) | 642 (±4%) | 613 (±7%) | 1104 (±3%) | 3570 |

Backtest (weeks 1-4 predicting weeks 5-8): average weekly error 5.5% for the total.
The ± figures are the average backtest error by city, not a confidence interval.
The forecast assumes no change in price or service and ignores holidays.
