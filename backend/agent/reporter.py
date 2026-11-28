"""
reporter.py — UX findings report generator (Phase 5).

Stub: import-safe, raises NotImplementedError if called before Phase 5.
"""


class ReportGenerator:
    """
    Takes a completed run record and produces:
      - An HTML report (printable to PDF via browser Ctrl+P)
      - A structured JSON export
    Findings are sorted by severity: Critical > High > Medium > Low.
    """

    def __init__(self, run: dict):
        self.run = run

    def generate_html(self, output_path: str) -> str:
        raise NotImplementedError("ReportGenerator implemented in Phase 5")

    def generate_json(self, output_path: str) -> str:
        raise NotImplementedError("ReportGenerator implemented in Phase 5")
