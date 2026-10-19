"""Objects loaded once at startup and shared by the routes."""
runtime: dict = {}  # "clf" -> the loaded classifier


def classifier():
    return runtime["clf"]
