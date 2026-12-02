# מטרת הקובץ: ייצוא כללי סיכום ותוויות אימון המבוססים על נתונים זמינים.
"""Rule-based coaching flags grounded in measured event and pose evidence."""

from .rules import summarize_coaching_context, technique_flags

__all__ = ["summarize_coaching_context", "technique_flags"]
