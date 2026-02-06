from django.apps import AppConfig


class OzalOnlineConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "ozal_online"
    verbose_name = "Özal Online"

    def ready(self):
        # Signal kayıtları
        from . import signals  # noqa: F401

