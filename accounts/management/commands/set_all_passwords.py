from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = "Tüm kullanıcıların şifresini belirtilen değere set eder (hash'li)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            default="515546ams",
            help="Ayarlanacak yeni şifre (varsayılan: 515546ams)",
        )
        parser.add_argument(
            "--exclude-superusers",
            action="store_true",
            help="Superuser hesaplarını hariç tut",
        )

    def handle(self, *args, **options):
        password = options["password"]
        exclude_superusers = bool(options["exclude_superusers"])

        User = get_user_model()
        qs = User.objects.all()
        if exclude_superusers:
            qs = qs.filter(is_superuser=False)

        total = qs.count()
        updated = 0

        for user in qs.iterator():
            user.set_password(password)
            user.save(update_fields=["password"])
            updated += 1

        self.stdout.write(self.style.SUCCESS(f"OK: {updated}/{total} kullanıcının şifresi güncellendi."))

