from django.test.runner import DiscoverRunner


class KeepDBRunner(DiscoverRunner):
    """Reuses the test database instead of dropping it after every run.

    Supabase's connection pooler keeps one session open on the test database,
    which makes DROP DATABASE fail at the end of a run. Tests roll back their
    changes, so keeping the (empty) test database is safe.
    """

    def __init__(self, *args, **kwargs):
        kwargs["keepdb"] = True
        super().__init__(*args, **kwargs)