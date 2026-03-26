# CSC 501 – Programming Language Co-Usage Analysis

Analysis of programming language co-usage patterns on Stack Overflow using frequent itemset mining, topic modeling, graph analysis, and visualization.

## Authors

- Nitin Gupta — ngupta@uvic.ca
- Bachan Ghimire — V00996378

## Project Structure

```
csc501/
├── raw_data/       # Source datasets and data description
├── report/         # LaTeX report (IEEE format, synced to Overleaf)
└── project_description.md
```

## Overview

### Phase 1 — Data Collection and Preparation
- SQL + relational algebra to union questions and answers, join with tags and users
- Filter: remove multi-tag questions, users with only one language, languages used only once per user
- Export cleaned per-user language baskets to CSV

### Phase 2 — Data Analysis and Visualization
- **FP-Growth** — frequent language co-occurrence mining (`support=0.02`, `confidence=0.5`)
- **LDA** — topic modeling treating each user as a document (`k=25`, `seed=0`, `20 iterations`)
- **Graph analysis (Neo4j)** — model language co-usage as a graph: languages as nodes, edge weight = number of users who use both; run community detection and centrality analysis
- **Visualizations** — co-occurrence heatmap, FP-Growth association network, LDA topic word clouds, Neo4j graph layout

### Phase 3 — Insight Discovery
- Which language combinations appear most frequently together?
- What clusters of related languages emerge from LDA topics?
- Which languages are most central in the co-usage graph (Neo4j)?
- Do graph communities align with LDA topics?

See [`raw_data/README.md`](raw_data/README.md) for dataset details.
