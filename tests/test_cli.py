import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bangla_comment_triage.cli import main


def test_cli_triage(capsys):
    assert main(["triage", "dam koto?"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["intent"] == "price" and data["language"] == "banglish"


def test_cli_batch_json(tmp_path, capsys):
    csv_file = tmp_path / "c.csv"
    csv_file.write_text("comment,author\ndam koto?,Rahim\n1 ta nibo,Karim\n",
                        encoding="utf-8")
    assert main(["batch", str(csv_file), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["summary"]["total"] == 2
    assert data["queue"][0]["intent"] == "order"  # P1 first


def test_cli_missing_file(capsys):
    assert main(["batch", "/nonexistent/comments.csv"]) == 2
    assert "error:" in capsys.readouterr().err
