"""Obergrenzen gegen versehentliche oder bösartige Massendaten. Als Modulattribute, damit
Tests sie per monkeypatch verkleinern können."""

MAX_BUCKETS = 50
MAX_LABELS = 50
MAX_TASKS = 5000  # je Plan
MAX_CHECKLIST_ITEMS = 20  # je Aufgabe, wie im Planner
MAX_LINKS = 20  # je Aufgabe
MAX_HIDDEN_PLANS = 500  # im Kalender ausgeblendet
MAX_EXPORT_PLANS = 500  # Pläne je Kalenderdatei
