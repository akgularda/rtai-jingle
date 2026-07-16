from rtai_jingle.app import build_parser, self_test


def test_source_distribution_self_test_passes() -> None:
    assert self_test() == []


def test_self_test_flag_is_parseable_without_starting_qt() -> None:
    assert build_parser().parse_args(["--self-test"]).self_test is True

