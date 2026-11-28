### official

| | test 0 | test 1 | test 2 | test 3 | test 4 | test 5 | test 6 | test 7 | test 8 | test 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| tree walk | 0.00 | 0.00 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |
| binary lifting | 0.00 | 0.00 | 2.60 | 11.27 | 9.93 | 7.07 | 12.30 | 14.47 | 10.72 | 11.48 |
| offline Tarjan | 0.00 | 0.00 | 2.06 | 7.39 | 5.95 | 5.24 | 8.87 | 8.56 | 6.97 | 6.30 |
| KRT + Tarjan | 0.00 | 0.00 | 1.59 | 3.98 | 2.86 | 4.84 | 8.03 | 6.05 | 4.03 | 4.72 |
| small-to-large | 0.00 | 0.00 | 1.26 | 5.18 | 5.74 | 3.43 | 8.66 | 5.49 | 4.69 | 5.06 |
| KRT + sparse table | 0.00 | 0.00 | 1.08 | 1.73 | 2.52 | 3.29 | 4.68 | 5.92 | 3.08 | 2.97 |
| first version, union by rank (wrong) | 0.00 (wrong) | 0.00 (wrong) | 2.20 (wrong) | 6.93 (wrong) | 5.75 (wrong) | 7.35 (wrong) | 9.60 (wrong) | 12.99 (wrong) | 10.04 (wrong) | 6.58 (wrong) |

### adversarial

| | random | path | star | equal |
|---|---|---|---|---|
| tree walk | N/A | N/A | N/A | N/A |
| binary lifting | 10.63 | 6.97 | 6.66 | 8.90 |
| offline Tarjan | 8.02 | 7.59 | 4.89 | 4.55 |
| KRT + Tarjan | 5.43 | 3.44 | 2.41 | 2.75 |
| small-to-large | 5.75 | 11.04 | 2.46 | 3.69 |
| KRT + sparse table | 3.89 | 1.77 | 2.31 | 2.49 |
| first version, union by rank (wrong) | 9.78 (wrong) | 3.49 (wrong) | 3.59 | 5.51 (wrong) |

### scaling

| | n=1000 | n=2000 | n=5000 | n=10000 | n=20000 | n=50000 | n=100000 | n=200000 |
|---|---|---|---|---|---|---|---|---|
| tree walk | 0.84 | 3.10 | 25.82 | N/A | N/A | N/A | N/A | N/A |
| binary lifting | 0.01 | 0.03 | 0.08 | 0.44 | 0.66 | 2.17 | 3.30 | 9.72 |
| offline Tarjan | 0.01 | 0.03 | 0.09 | 0.30 | 0.39 | 1.57 | 2.17 | 6.91 |
| KRT + Tarjan | 0.01 | 0.02 | 0.08 | 0.19 | 0.25 | 0.82 | 1.22 | 3.53 |
| small-to-large | 0.02 | 0.02 | 0.06 | 0.23 | 0.31 | 0.90 | 1.46 | 5.45 |
| KRT + sparse table | 0.01 | 0.02 | 0.04 | 0.14 | 0.29 | 0.45 | 1.38 | 2.99 |
| first version, union by rank (wrong) | 0.01 (wrong) | 0.03 (wrong) | 0.10 (wrong) | 0.36 (wrong) | 0.38 (wrong) | 1.61 (wrong) | 2.10 (wrong) | 6.97 (wrong) |

