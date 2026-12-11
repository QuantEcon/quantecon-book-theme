"""Write a page-history snapshot: ``python -m quantecon_book_theme.history_snapshot``.

See quantecon_book_theme.page_history for the format and ``--help`` for the
arguments.
"""

import sys

from .page_history import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
