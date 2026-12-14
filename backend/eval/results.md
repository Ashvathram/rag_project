# Retrieval eval

38 questions over the sample corpus in `data/sample`. A hit needs the right document and the evidence text in the same chunk.

| chunk size | mode | recall@1 | recall@3 | recall@5 | MRR@10 | ms/query |
|---|---|---|---|---|---|---|
| 300 | vector (best) | 0.97 | 1.00 | 1.00 | 0.987 | 83 |
| 300 | keyword | 0.82 | 0.92 | 0.97 | 0.872 | 2 |
| 300 | hybrid | 0.87 | 1.00 | 1.00 | 0.934 | 85 |
| 800 | vector | 0.89 | 0.95 | 1.00 | 0.934 | 84 |
| 800 | keyword | 0.84 | 1.00 | 1.00 | 0.917 | 2 |
| 800 | hybrid | 0.92 | 0.97 | 1.00 | 0.954 | 83 |
| 1500 | vector | 0.66 | 0.92 | 0.95 | 0.787 | 105 |
| 1500 | keyword | 0.84 | 1.00 | 1.00 | 0.917 | 2 |
| 1500 | hybrid | 0.76 | 0.97 | 1.00 | 0.871 | 107 |

Questions the best configuration (300 chars, vector) missed in the top 5:

- none
