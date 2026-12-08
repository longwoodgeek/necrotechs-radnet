"""Harmless, read-only RadNet terminal Easter eggs."""


def is_marshmello(selection):
    """Match the hidden command without interpreting other input."""
    return isinstance(selection, str) and selection.strip().casefold() == "marshmello"


def goose_message():
    """Return printable ASCII; safe for narrow and ANSI-free terminals."""
    return (
        "RADNET:// WATERFOWL DETECTED\n"
        "      __\n"
        "    >(o )\n"
        "     (  .>\n"
        "      \\_)\n"
        "\n"
        "HONK!\n"
        "A goose has entered the network.\n"
        "It requests one (1) marshmello.\n"
        "THE NETWORK REMEMBERS."
    )
