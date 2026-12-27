"""Read, clean and validate the game configuration file."""

import json
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Config(BaseModel):
    """Store and validate Pac-Man configuration."""

    model_config = ConfigDict(strict=True)

    highscore_filename: str = Field(default="highscores.json", min_length=1)
    width: int = Field(default=7, ge=5, le=60)
    height: int = Field(default=5, ge=5, le=40)
    lives: int = Field(default=3, ge=1, le=99)
    pacgums: int = Field(default=42, ge=1)
    points_per_pacgum: int = Field(default=10, ge=1, le=100000)
    points_per_super_pacgum: int = Field(default=50, ge=1, le=100000)
    points_per_ghost: int = Field(default=200, ge=1, le=100000)
    seed: int = Field(default=42, ge=0)
    level_max_time: int = Field(default=90, ge=1, le=3600)


def read_config(path: str) -> str:
    """Read the configuration file and return its contents."""
    try:
        with open(path, encoding="utf-8-sig") as file:
            return file.read()
    except (OSError, UnicodeDecodeError) as error:
        print(f"Could not read configuration file: {error}")
        return ""


def remove_comments(text: str) -> str:
    """Remove comments from configuration text."""
    parsed_text = ""
    lines = text.splitlines()
    for line in lines:
        if line.lstrip().startswith("#"):
            line = ""
        parsed_text += line + "\n"
    return parsed_text


def parse_config(config: str) -> Config:
    """Parse and validate the configuration."""
    try:
        conf = json.loads(config)
    except (ValueError, RecursionError) as error:
        print(f"Invalid configuration format: {error}")
        return Config()
    if not isinstance(conf, dict):
        print("Invalid configuration: expected an object { ... }")
        return Config()
    if "pacgum" in conf:
        conf.setdefault("pacgums", conf.pop("pacgum"))
    for name, info in Config.model_fields.items():
        if name not in conf:
            print(f"Missing key: {name}, using default: {info.default}")
    try:
        return Config(**conf)
    except ValidationError as error:
        for error_info in error.errors():
            field = error_info["loc"][0]

            if not isinstance(field, str):
                continue

            default = Config.model_fields[field].default

            print(f"Invalid field: {field}")
            print(f"Using default: {default}")

            conf[field] = default

    return Config(**conf)


if __name__ == "__main__":
    text = read_config("config.json")
    cleaned = remove_comments(text)
    config = parse_config(cleaned)

    print(config)
