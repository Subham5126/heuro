"""Convenience wrapper to rebuild knowledge graph and regenerate answers."""

from heuro.config.settings import get_settings
from heuro.cli import run_graph_build
from heuro.queries.all_answers import run_all_questions

if __name__ == "__main__":
    s = get_settings()
    run_graph_build(s)
    run_all_questions(s)
