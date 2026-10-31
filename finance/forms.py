from django import forms
from .models import FinansalIslem, Kategori

class FinansalIslemForm(forms.ModelForm):
    class Meta:
        model = FinansalIslem
        fields = ['baslik', 'islem_tipi', 'kategori', 'tutar', 'tarih', 'durum', 'tekrar_tipi', 'toplam_taksit', 'mevcut_taksit']
        widgets = {
            'baslik': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Su Faturası'}),
            'islem_tipi': forms.Select(attrs={'class': 'form-select'}),
            'kategori': forms.Select(attrs={'class': 'form-select'}),
            'tutar': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'tarih': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'durum': forms.Select(attrs={'class': 'form-select'}),
            'tekrar_tipi': forms.Select(attrs={'class': 'form-select'}),
            'toplam_taksit': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Opsiyonel (Örn: 12)'}),
            'mevcut_taksit': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Opsiyonel (Örn: 1)'}),
        }


class KategoriForm(forms.ModelForm):
    class Meta:
        model = Kategori
        fields = ['isim']
        widgets = {
            'isim': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Yeni Kategori Adı'}),
        }
    
