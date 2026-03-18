from __future__ import annotations
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Run database migrations (optionally create migrations in dev/CI)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--makemigrations",
            action="store_true",
            help="Also run makemigrations before migrate.",
        )
        parser.add_argument(
            "--no-migrate",
            action="store_true",
            help="Skip running migrate",
        )
        parser.add_argument(
            "--no-input",
            action="store_true",
            help="Run non-interactively",
        )
        parser.add_argument(
            "--database",
            default=None,
            help="Database to migrate",
        )

    def handle(self, *args, **options):
        run_makemigrations = options["makemigrations"]
        skip_migrate = options["no_migrate"]
        no_input = options["no_input"]
        database = options["database"]

        common_kwargs = {"interactive": False} if no_input else {}
        migrate_kwargs = dict(common_kwargs)

        if database:
            migrate_kwargs["database"] = database

        try:
            if run_makemigrations:
                self.stdout.write("makemigrations...")
                call_command("makemigrations", **common_kwargs)

            if not skip_migrate:
                self.stdout.write("migrate...")
                call_command("migrate", **migrate_kwargs)

            self.stdout.write(self.style.SUCCESS("relay complete"))

        except Exception as e:
            raise CommandError(f"relay failed: {e}") from e