"""
Windows encoding fix — Must be imported FIRST in any script entry point.
Sets stdout/stderr to UTF-8 to prevent UnicodeEncodeError with Rich.
"""
import sys
import io
import os

def fix_encoding():
    """Fix Windows console encoding to UTF-8. Safe to call multiple times."""
    if sys.platform != "win32":
        return

    # Only wrap if not already wrapped with UTF-8
    if hasattr(sys.stdout, 'encoding') and sys.stdout.encoding == 'utf-8':
        return

    try:
        sys.stdout = io.TextIOWrapper(
            sys.stdout.buffer, encoding="utf-8", errors="replace"
        )
        sys.stderr = io.TextIOWrapper(
            sys.stderr.buffer, encoding="utf-8", errors="replace"
        )
    except (AttributeError, ValueError):
        # Already wrapped or buffer closed — skip
        pass

    os.environ["PYTHONIOENCODING"] = "utf-8"


# Auto-fix on import
fix_encoding()
