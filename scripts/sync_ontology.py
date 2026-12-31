"""Refresh the reference copy from the CLI's bundled ontology."""

from pathlib import Path

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    source = root / "src/docbokki/ontology.yaml"
    (root / "docs/ontology/docbokki.yaml").write_bytes(source.read_bytes())
