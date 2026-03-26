# Programming Language Co-Usage Analysis

## Project Goals

- Explore whether people who use one programming language tend to use certain others.
- Use StackOverflow activity to discover patterns, frequent language combinations, and clusters of related languages.

## Data

| File | Description |
|------|-------------|
| `posts.csv` | Questions/answers with tags |
| `users.csv` | User IDs |
| `poststags.csv` | Tags for posts |
| `languages.csv` | List of valid programming-language tags |

## Processing

- RA + SQL to union Questions & Answers on Post ID (with post ID being parent to answer tuples)
- Clean to remove: multi-tag questions, users with only one language, and languages used only once per user
- Export the processed data to CSV

## Analysis Steps

1. Build baskets: each user → list of languages they use
2. Convert baskets into libsvm format for document-style modeling
3. Run two major analyses:
   - Frequent itemset mining (FP-Growth)
   - Topic modeling (LDA clustering)

## Algorithms Used

### FP-Growth
- Finds frequent combinations of languages used together
- Parameters: `support = 0.02`, `confidence = 0.5`

### LDA (Latent Dirichlet Allocation)
- Treats each user as a "document" and languages as "words"
- Discovers clusters ("topics") of languages that tend to co-occur
- Parameters: `k = 25` clusters, `seed = 0`, `20` iterations
