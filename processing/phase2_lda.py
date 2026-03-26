"""
LDA topic modeling on language baskets.
k=25 topics, batch learning, seed=0 for reproducibility.
"""

import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.decomposition import LatentDirichletAllocation
import numpy as np
import os

OUT = "../output"
N_TOPICS = 25
SEED = 0
N_ITER = 20
TOP_N_WORDS = 10

print("Loading baskets...")
df = pd.read_csv(f"{OUT}/baskets.csv")
docs = df["languages"].apply(lambda x: x.replace("|", " ")).tolist()
print(f"  {len(docs):,} users")

vectorizer = CountVectorizer()
X = vectorizer.fit_transform(docs)
vocab = vectorizer.get_feature_names_out()
print(f"  vocabulary: {len(vocab)} languages")

print(f"Fitting LDA (k={N_TOPICS})...")
lda = LatentDirichletAllocation(
    n_components=N_TOPICS,
    random_state=SEED,
    max_iter=N_ITER,
    learning_method="batch"
)
user_topic_matrix = lda.fit_transform(X)
print(f"  log-likelihood: {lda.bound_:.2f}")

# top languages per topic
topics = []
for topic_idx, topic in enumerate(lda.components_):
    top_indices = topic.argsort()[-TOP_N_WORDS:][::-1]
    top_langs = [(vocab[i], round(topic[i] / topic.sum(), 4)) for i in top_indices]
    for rank, (lang, weight) in enumerate(top_langs):
        topics.append({
            "topic": topic_idx,
            "rank": rank + 1,
            "language": lang,
            "weight": weight
        })

df_topics = pd.DataFrame(topics)
df_topics.to_csv(f"{OUT}/lda_topics.csv", index=False)

dominant_topic = user_topic_matrix.argmax(axis=1)
df["dominant_topic"] = dominant_topic
df["topic_score"] = user_topic_matrix.max(axis=1).round(4)
df[["userid", "dominant_topic", "topic_score"]].to_csv(f"{OUT}/lda_user_topics.csv", index=False)

print(f"\nTopic summaries:")
for t in range(N_TOPICS):
    top = df_topics[df_topics["topic"] == t].head(TOP_N_WORDS)
    langs = ", ".join(top["language"].tolist())
    user_count = (dominant_topic == t).sum()
    print(f"  Topic {t:2d} ({user_count:6,} users): {langs}")

print(f"\nTopics      -> {OUT}/lda_topics.csv")
print(f"User topics -> {OUT}/lda_user_topics.csv")
