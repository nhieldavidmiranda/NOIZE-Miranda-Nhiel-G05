from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from mutagen import File as MutagenFile

from accounts.models import Category, Sound

CATEGORIES = [
    ("Animals", "Animal sounds"),
    ("Nature", "Weather and natural sounds"),
    ("Cartoon", "Funny and playful sounds"),
    ("Effects", "Sound effects"),
    ("Music", "Instruments and music"),
]

# (title, category, file name in the seed_sounds folder)
SOUNDS = [
    ("Dog Bark", "Animals", "dog_bark.mp3"),
    ("Cat Meow", "Animals", "cat_meow.mp3"),
    ("Birds Chirping", "Animals", "bird_chirp.mp3"),
    ("Thunder", "Nature", "thunder.mp3"),
    ("Explosion", "Nature", "explode.mp3"),
    ("Flowing Water", "Nature", "flow.mp3"),
    ("Laughing", "Cartoon", "laugh.mp3"),
    ("Monster", "Cartoon", "monster.mp3"),
    ("Lyre", "Cartoon", "harp.mp3"),
    ("Applause", "Effects", "applause.mp3"),
    ("Typing", "Effects", "typing.mp3"),
    ("Beeping", "Effects", "beep.mp3"),
    ("Electric Guitar", "Music", "electric_guitar.mp3"),
    ("Harmonica", "Music", "harmonica.mp3"),
    ("Gong", "Music", "gong.mp3"),
]


class Command(BaseCommand):
    help = "Loads the default categories and built-in sounds. Safe to run more than once."

    def handle(self, *args, **options):
        seed_dir = Path(settings.BASE_DIR) / "seed_sounds"
        if not seed_dir.is_dir():
            self.stderr.write(self.style.ERROR(f"Folder not found: {seed_dir}"))
            return

        categories = {}
        for name, description in CATEGORIES:
            category = Category.objects.filter(name__iexact=name).first()
            if category is None:
                category = Category.objects.create(name=name, description=description)
                self.stdout.write(f"Added category: {name}")
            categories[name] = category

        added = 0
        for title, category_name, filename in SOUNDS:
            if Sound.objects.filter(title__iexact=title, uploaded_by__isnull=True).exists():
                self.stdout.write(f"Skipped (already exists): {title}")
                continue

            path = seed_dir / filename
            if not path.is_file():
                self.stderr.write(self.style.WARNING(f"Missing file: {filename}"))
                continue

            audio = MutagenFile(str(path))
            length = round(audio.info.length, 2)

            sound = Sound(
                title=title,
                category=categories[category_name],
                duration_seconds=Decimal(str(length)),
                is_custom=False,
                uploaded_by=None,
            )
            with open(path, "rb") as audio_file:
                sound.file_path.save(filename, File(audio_file), save=False)
            sound.save()
            added += 1
            self.stdout.write(f"Added sound: {title} ({length}s)")

        self.stdout.write(self.style.SUCCESS(f"Done. {added} sound(s) added."))