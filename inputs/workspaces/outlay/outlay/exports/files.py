def target(settings, month, name):
    """Where the file of an export goes."""
    settings.data.mkdir(parents=True, exist_ok=True)
    return settings.data / f"{month}-{name}"
