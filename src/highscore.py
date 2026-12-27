"""Load, store and save the high scores."""

import json

from dataclasses import dataclass


@dataclass
class Score:
    """Represent a highscore entry."""

    name: str
    score: int


class HighScore:
    """Manage persistent Pac-Man high scores."""

    def __init__(self, filename: str) -> None:
        """Initialize an empty high-score list."""
        self.scores: list[Score] = []
        self.filename = filename

    def add_score(self, name: str, score: int) -> None:
        """Add a score and keep only the top ten scores."""
        scr = Score(name, score)
        self.scores.append(scr)
        self.scores.sort(key=lambda x: x.score, reverse=True)
        if len(self.scores) > 10:
            self.scores.pop()

    @staticmethod
    def is_valid(entry: object) -> bool:
        """Return True if a loaded entry is a usable high score."""
        if not isinstance(entry, dict):
            return False
        name = entry.get("name")
        score = entry.get("score")
        if not isinstance(name, str) or len(name) > 10:
            return False
        if not name.replace(" ", "").isalnum():
            return False
        return type(score) is int and score >= 0

    def load(self) -> None:
        """Load high scores, skipping the entries that are not valid."""
        self.scores = []
        try:
            with open(self.filename, "r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            return
        except (OSError, ValueError, RecursionError) as error:
            print(f"Could not read high scores: {error}")
            return

        if not isinstance(data, list):
            print("Invalid high-score file: expected a list")
            return

        for entry in data:
            if self.is_valid(entry):
                self.scores.append(Score(entry["name"], entry["score"]))
            else:
                print("Skipping an invalid high-score entry")

        self.scores.sort(key=lambda x: x.score, reverse=True)
        self.scores = self.scores[:10]

    def save(self) -> None:
        """Dump high scores to the JSON file."""
        json_scores = []
        for x in self.scores:
            json_scores.append({"name": x.name, "score": x.score})
        try:
            with open(self.filename, "w", encoding="utf-8") as file:
                json.dump(json_scores, file)
        except (OSError, ValueError) as error:
            print(f"Could not save high scores: {error}")
