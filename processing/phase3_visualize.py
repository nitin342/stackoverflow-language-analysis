# Phase 3 - figures for the report
# Reads from output/ and writes PNGs to output/figures/

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import networkx as nx
from collections import defaultdict
from itertools import combinations
import os

OUT  = "../output"
FIGS = "../output/figures"
os.makedirs(FIGS, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
})
KW_BLUE   = (0/255, 70/255, 150/255)
CMT_GREEN = (50/255, 110/255, 50/255)


# 1. Co-occurrence heatmap

print("1. Co-occurrence heatmap...")
df_baskets = pd.read_csv(f"{OUT}/baskets.csv")
baskets = df_baskets["languages"].apply(lambda x: x.split("|")).tolist()

edge_weights = defaultdict(int)
for basket in baskets:
    for a, b in combinations(sorted(basket), 2):
        edge_weights[(a, b)] += 1

df_centrality = pd.read_csv(f"{OUT}/neo4j_centrality.csv")
top20 = df_centrality.head(20)["language"].tolist()

matrix = pd.DataFrame(0, index=top20, columns=top20)
for (a, b), w in edge_weights.items():
    if a in top20 and b in top20:
        matrix.loc[a, b] = w
        matrix.loc[b, a] = w

fig, ax = plt.subplots(figsize=(10, 8))
mask = np.eye(len(top20), dtype=bool)
sns.heatmap(
    matrix, mask=mask, ax=ax,
    cmap="Blues", linewidths=0.3, linecolor="#ddd",
    annot=False, fmt="d",
    cbar_kws={"label": "Users co-using both languages", "shrink": 0.75}
)
ax.set_title("Programming Language Co-occurrence (Top 20 by Weight)", fontsize=13, pad=12)
ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha="right", fontsize=8)
ax.set_yticklabels(ax.get_yticklabels(), rotation=0, fontsize=8)
plt.tight_layout()
plt.savefig(f"{FIGS}/heatmap.png", dpi=150, bbox_inches="tight")
plt.close()
print("   heatmap.png saved")


# 2. FP-Growth rule network (lift >= 2)

print("2. FP-Growth rule network...")
df_rules = pd.read_csv(f"{OUT}/fp_rules.csv")
strong = df_rules[df_rules["lift"] >= 2.0].copy()

G = nx.DiGraph()
for _, row in strong.iterrows():
    ants = [a.strip() for a in row["antecedents"].split(",")]
    cons = [c.strip() for c in row["consequents"].split(",")]
    for a in ants:
        for c in cons:
            if G.has_edge(a, c):
                if row["lift"] > G[a][c]["lift"]:
                    G[a][c].update({"lift": row["lift"], "confidence": row["confidence"]})
            else:
                G.add_edge(a, c, lift=row["lift"], confidence=row["confidence"])

pos = nx.spring_layout(G, seed=42, k=2.5)
lifts = [G[u][v]["lift"] for u, v in G.edges()]
max_lift = max(lifts)
edge_widths = [1 + 3 * (l / max_lift) for l in lifts]
edge_colors = [plt.cm.YlOrRd(0.2 + 0.8 * (l / max_lift)) for l in lifts]
node_sizes  = {n: 300 + 80 * G.degree(n) for n in G.nodes()}

fig, ax = plt.subplots(figsize=(11, 8))
nx.draw_networkx_nodes(G, pos, ax=ax,
    node_size=[node_sizes[n] for n in G.nodes()],
    node_color=[KW_BLUE], alpha=0.85)
nx.draw_networkx_labels(G, pos, ax=ax, font_size=7, font_color="white", font_weight="bold")
nx.draw_networkx_edges(G, pos, ax=ax,
    width=edge_widths, edge_color=edge_colors,
    arrows=True, arrowsize=12,
    connectionstyle="arc3,rad=0.08",
    min_source_margin=12, min_target_margin=12)

sm = plt.cm.ScalarMappable(cmap=plt.cm.YlOrRd, norm=plt.Normalize(vmin=min(lifts), vmax=max_lift))
sm.set_array([])
plt.colorbar(sm, ax=ax, shrink=0.6, label="Lift")
ax.set_title("FP-Growth Association Rules (lift $\\geq$ 2)", fontsize=13)
ax.axis("off")
plt.tight_layout()
plt.savefig(f"{FIGS}/fp_network.png", dpi=150, bbox_inches="tight")
plt.close()
print("   fp_network.png saved")


# 3. LDA topic heatmap - 12 largest topics, top 8 langs each

print("3. LDA topic heatmap...")
df_topics = pd.read_csv(f"{OUT}/lda_topics.csv")
df_users  = pd.read_csv(f"{OUT}/lda_user_topics.csv")

topic_sizes = df_users.groupby("dominant_topic").size().sort_values(ascending=False)
top_topics  = topic_sizes.head(12).index.tolist()

top_langs_per_topic = (
    df_topics[df_topics["topic"].isin(top_topics)]
    .sort_values(["topic", "rank"])
    .groupby("topic")
    .head(8)
)

pivot = top_langs_per_topic.pivot_table(
    index="topic", columns="language", values="weight", fill_value=0
)
pivot.index = [f"Topic {i}\n({topic_sizes[i]:,} users)" for i in pivot.index]

fig, ax = plt.subplots(figsize=(14, 6))
sns.heatmap(pivot, ax=ax, cmap="YlGnBu", linewidths=0.3, linecolor="#ddd",
            cbar_kws={"label": "Topic-language weight", "shrink": 0.6})
ax.set_title("LDA: Top Languages per Topic (12 largest topics)", fontsize=13, pad=12)
ax.set_xlabel("")
ax.set_ylabel("")
ax.set_xticklabels(ax.get_xticklabels(), rotation=45, ha="right", fontsize=8)
ax.set_yticklabels(ax.get_yticklabels(), rotation=0, fontsize=9)
plt.tight_layout()
plt.savefig(f"{FIGS}/lda_topics.png", dpi=150, bbox_inches="tight")
plt.close()
print("   lda_topics.png saved")

print(f"\nAll figures in {FIGS}/")
