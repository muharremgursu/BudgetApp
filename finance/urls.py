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
    
]