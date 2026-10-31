from django.contrib import admin
from .models import Kategori, FinansalIslem

@admin.register(Kategori)
class KategoriAdmin(admin.ModelAdmin):
    list_display = ('isim',)

@admin.register(FinansalIslem)
class FinansalIslemAdmin(admin.ModelAdmin):
    list_display = ('baslik', 'islem_tipi', 'tarih', 'tutar', 'durum', 'tekrar_tipi')
    list_filter = ('islem_tipi', 'durum', 'tekrar_tipi', 'kategori')
    search_fields = ('baslik',)

