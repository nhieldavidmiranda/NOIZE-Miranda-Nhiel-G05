from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand

from accounts.models import Sound, UserProfile


class Command(BaseCommand):
    help = (
        "Uploads the files from the local media/ folder to Supabase Storage. "
        "Safe to run more than once: files already in the bucket are skipped."
    )

    def handle(self, *args, **options):
        if not settings.USE_SUPABASE_STORAGE:
            self.stderr.write(
                self.style.ERROR("Set USE_SUPABASE_STORAGE=True in .env first.")
            )
            return

        local_root = Path(settings.BASE_DIR) / "media"

        names = [s.file_path.name for s in Sound.objects.all() if s.file_path.name]
        names += [
            p.avatar_path.name for p in UserProfile.objects.all() if p.avatar_path.name
        ]

        uploaded = skipped = missing = 0
        for name in names:
            if default_storage.exists(name):
                skipped += 1
                continue

            local_file = local_root / name
            if not local_file.is_file():
                missing += 1
                self.stderr.write(self.style.WARNING(f"Not found locally: {name}"))
                continue

            with open(local_file, "rb") as handle:
                default_storage.save(name, File(handle))
            uploaded += 1
            self.stdout.write(f"Uploaded: {name}")

        self.stdout.write(
            self.style.SUCCESS(
                f"Done. Uploaded {uploaded}, already there {skipped}, missing {missing}."
            )
        )