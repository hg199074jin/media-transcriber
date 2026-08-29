def test_package_exposes_version_and_cli_entrypoint():
    import media_transcriber

    assert media_transcriber.__version__
    assert callable(media_transcriber.main)
