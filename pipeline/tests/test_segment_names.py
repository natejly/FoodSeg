from foodscan import segment as S


def test_multiword_name_kept():
    assert S.prompt_names(["mac and cheese"]) == ["mac and cheese"]
    assert S.prompt_origin(["mac and cheese"]) == {"mac and cheese": "mac and cheese"}


def test_simplify_opt_in_still_shortens():
    assert S.prompt_names(["red onion slices"], simplify_names=True) == ["onion slices"]
