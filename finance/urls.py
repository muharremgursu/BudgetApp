from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('islem-tamamla/<int:islem_id>/', views.islem_tamamla, name='islem_tamamla'),
    path('raporlar/', views.raporlar, name='raporlar'),
    path('yeni-ekle/', views.yeni_ekle, name='yeni_ekle'), # Yeni satır
    path('profil/', views.profil, name='profil'),
    path('kategoriler/', views.kategori_yonet, name='kategori_yonet'),
    path('kategori-sil/<int:kategori_id>/', views.kategori_sil, name='kategori_sil'),
    path('islem-duzenle/<int:islem_id>/', views.islem_duzenle, name='islem_duzenle'),
    path('islem-sil/<int:islem_id>/', views.islem_sil, name='islem_sil'),
    path('arsiv/', views.arsiv, name='arsiv'),
    path('api/ara/', views.islem_ara_api, name='islem_ara_api'),
    path('disa-aktar/', views.disa_aktar_csv, name='disa_aktar_csv'),
]
