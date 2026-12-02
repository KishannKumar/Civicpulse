
from photo_ai.text_classifier import TextClassifier


classifier = TextClassifier()

test_cases = [

    (
        "The drain near my house is full of plastic "
        "bottles and water cannot pass through.",
        "blocked_drain"
    ),

    (
        "The entire street is covered with water "
        "and vehicles cannot pass.",
        "flooding"
    ),

    (
        "There is a deep hole in the middle of "
        "the road near my house.",
        "pothole"
    ),

    (
        "Someone abandoned old mattresses and "
        "garbage beside the main road.",
        "illegal_dumping"
    ),

    (
        "The lamp outside my house has stopped "
        "working and the street is dark.",
        "streetlight_out"
    ),

    (
        "A very unpleasant rotten smell has been "
        "affecting the neighbourhood.",
        "bad_odour"
    )
]

correct = 0

for description, expected in test_cases:

    result = classifier.classify(description)

    predicted = result["category"]

    passed = predicted == expected

    correct += int(passed)

    print("\n" + "=" * 60)

    print("Description:", description)
    print("Expected:", expected)
    print("Predicted:", predicted)

    print(
        "Matching score:",
        result["matching_score"]
    )

    print(
        "Embedding dimensions:",
        result["embedding_dimension"]
    )

    print("Result:", "PASS" if passed else "FAIL")

    print("\nCategory scores:")

    for category, score in (
        result["category_scores"].items()
    ):
        print(f"  {category}: {score:.4f}")

print("\n--- NLP EVALUATION ---")

print("Total cases:", len(test_cases))
print("Correct predictions:", correct)

print(
    f"Sample accuracy: "
    f"{correct / len(test_cases) * 100:.2f}%"
)
