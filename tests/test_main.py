import random
import sys

import pytest

import main


def test_default_cli_prints_five_scored_names(capsys):
    assert "tkinter" not in sys.modules
    random.seed(0)
    main.main([])
    assert "tkinter" not in sys.modules
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 5
    for line in lines:
        name, score = line.split()
        assert name
        float(score)


def test_random_style_prints_names_without_scores(capsys):
    random.seed(1)
    main.main(["--style", "random", "-n", "3"])
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 3
    for line in lines:
        assert line
        assert " " not in line


def test_min_greater_than_max_exits(capsys):
    with pytest.raises(SystemExit) as caught:
        main.main(["--min-syl", "6", "--max-syl", "2"])
    assert caught.value.code not in (0, None)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "greater" in captured.err


def test_help_mentions_gui(capsys):
    with pytest.raises(SystemExit) as caught:
        main.main(["--help"])
    assert caught.value.code == 0
    assert "--gui" in capsys.readouterr().out
