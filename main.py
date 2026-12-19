"""Desktop entry and isolated worker entry."""

import sys

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        from lab.execution import worker

        worker(sys.argv[2])
    else:
        from lab.window import launch

        launch()
