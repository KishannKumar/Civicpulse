
import numpy as np

from photo_ai.text_classifier import TextClassifier


classifier = TextClassifier()

complaints = [

    "The drain outside my house is blocked with rubbish.",

    "Plastic waste is clogging the roadside drainage.",

    "There is a large pothole in the middle of the road."
]

embeddings = [
    np.asarray(classifier.embed_text(text))
    for text in complaints
]

print("\n--- EMBEDDING TEST ---")

print("Embedding dimensions:", len(embeddings[0]))

print("\nSimilar complaints:")

print(
    "Complaint 1 vs Complaint 2:",
    round(float(embeddings[0] @ embeddings[1]), 4)
)

print("\nDifferent complaints:")

print(
    "Complaint 1 vs Complaint 3:",
    round(float(embeddings[0] @ embeddings[2]), 4)
)
