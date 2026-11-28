"""
AI Job Auto Apply - Automated job application tool for AI positions.

This package provides tools for automating job applications to AI companies,
including resume generation, email sending, and web platform automation.
"""

__version__ = "0.1.0"
__author__ = "ATCBK"
__description__ = "AI Job Auto Apply - Automated job application tool for AI positions"

# Lazy imports to avoid circular dependencies and improve startup time
def __getattr__(name):
    """Lazy load main classes to improve import performance."""
    if name == "AIRecruitmentAgent":
        from .main import AIRecruitmentAgent
        return AIRecruitmentAgent
    elif name == "BatchEmailSender":
        from .send_emails import BatchEmailSender
        return BatchEmailSender
    elif name == "BossZhipinAutoApply":
        from .web_auto_apply import BossZhipinAutoApply
        return BossZhipinAutoApply
    elif name == "ApplicationTracker":
        from .tracker import ApplicationTracker
        return ApplicationTracker
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "__version__",
    "__author__",
    "__description__",
    "AIRecruitmentAgent",
    "BatchEmailSender",
    "BossZhipinAutoApply",
    "ApplicationTracker",
]
