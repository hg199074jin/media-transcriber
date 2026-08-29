"""Media Transcriber package."""

__version__ = "0.1.0"


def main() -> None:
    """Dispatch to the Typer CLI."""
    from .cli import app

    app()
