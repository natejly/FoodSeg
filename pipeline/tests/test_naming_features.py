import runpy


def test_naming_features_selfcheck():
    runpy.run_module("eval.user_hints.naming_features", run_name="__main__")
