from django.apps import AppConfig

class FinanceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'finance'

    def ready(self):
        # Uygulama hazır olduğunda signals dosyasını içe aktar
        import finance.signals