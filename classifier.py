"""
classifier.py
--------------
This file trains a simple Naive Bayes text classifier that looks at the
words in a task (e.g. "Submit project report by Friday") and predicts
which category it belongs to: Work, Personal, or Urgent.

How it works (in plain English):
1. We have a small list of example tasks with their correct category
   (this is our "training data").
2. CountVectorizer turns each sentence into numbers (it counts which
   words appear).
3. MultinomialNB (Naive Bayes) learns the pattern between words and
   categories from those numbers.
4. Once trained, we can feed it a brand new task and it will guess
   the category based on what it learned.
"""

from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB

# -------------------------------------------------
# STEP 1: Training data
# -------------------------------------------------
# Each tuple is (task_text, category).
# Feel free to add more examples later -- more examples = smarter model.
TRAINING_DATA = [
    # Work
    ("Finish the quarterly sales report", "Work"),
    ("Prepare slides for the client meeting", "Work"),
    ("Reply to boss email about project deadline", "Work"),
    ("Submit the project proposal", "Work"),
    ("Attend the team standup meeting", "Work"),
    ("Update the project timeline on Jira", "Work"),
    ("Review pull request from teammate", "Work"),
    ("Schedule a meeting with the manager", "Work"),
    ("Prepare invoice for the client", "Work"),
    ("Write documentation for the new feature", "Work"),

    # Personal
    ("Buy groceries for the week", "Personal"),
    ("Call mom to check on her health", "Personal"),
    ("Go to the gym for a workout", "Personal"),
    ("Clean the house this weekend", "Personal"),
    ("Watch a movie with friends", "Personal"),
    ("Book a table for dinner tonight", "Personal"),
    ("Plan the birthday party for sister", "Personal"),
    ("Water the plants in the garden", "Personal"),
    ("Read a book before sleeping", "Personal"),
    ("Pick up laundry from the dry cleaner", "Personal"),

    # Urgent
    ("Submit the assignment before midnight deadline", "Urgent"),
    ("Pay the electricity bill today or get disconnected", "Urgent"),
    ("Call the doctor immediately about test results", "Urgent"),
    ("Fix the production server that is down", "Urgent"),
    ("Renew passport before it expires tomorrow", "Urgent"),
    ("Send the urgent email reply to client now", "Urgent"),
    ("Catch the flight in two hours", "Urgent"),
    ("Submit tax filing before the deadline today", "Urgent"),
    ("Resolve the critical bug in production immediately", "Urgent"),
    ("Pick up kids from school right now", "Urgent"),
]


class TaskClassifier:
    """A small wrapper class that trains itself once and can then
    predict the category for any new task text."""

    def __init__(self):
        # CountVectorizer: turns text into numeric word-count vectors.
        # stop_words="english" removes common filler words like "the", "is".
        self.vectorizer = CountVectorizer(stop_words="english")

        # MultinomialNB: the Naive Bayes algorithm best suited for word counts.
        self.model = MultinomialNB()

        self._train()

    def _train(self):
        texts = [t[0] for t in TRAINING_DATA]
        labels = [t[1] for t in TRAINING_DATA]

        # Convert training sentences into numeric vectors
        X = self.vectorizer.fit_transform(texts)

        # Train the Naive Bayes model on those vectors + their labels
        self.model.fit(X, labels)

    def predict(self, task_text: str) -> str:
        """Given a new task's text, return the predicted category."""
        if not task_text or not task_text.strip():
            return "Personal"  # safe default for empty input

        X_new = self.vectorizer.transform([task_text])
        prediction = self.model.predict(X_new)[0]
        return prediction


# Create ONE shared classifier instance when this module is imported,
# so we don't retrain the model on every single request (would be slow).
task_classifier = TaskClassifier()


if __name__ == "__main__":
    # Quick manual test you can run with: python classifier.py
    samples = [
        "Finish the report for the client by tomorrow",
        "Buy milk and eggs from the store",
        "Server is down, fix it right now",
    ]
    for s in samples:
        print(f"{s!r:55} -> {task_classifier.predict(s)}")
