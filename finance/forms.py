from decimal import Decimal
from django import forms
from .models import FinansalIslem, Kategori

TR_TARIH_FORMATLARI = ['%d/%m/%Y', '%d.%m.%Y', '%d-%m-%Y', '%Y-%m-%d']


class FinansalIslemForm(forms.ModelForm):
    tarih = forms.DateField(
        input_formats=TR_TARIH_FORMATLARI,
        widget=forms.DateInput(
            format='%d/%m/%Y',
            attrs={
                'class': 'form-control tr-date-input',
                'type': 'text',
                'inputmode': 'numeric',
                'placeholder': 'GG/AA/YYYY',
                'maxlength': '10',
                'autocomplete': 'off',
            },
        ),
        error_messages={
            'invalid': 'Geçerli bir tarih girin (GG/AA/YYYY).',
            'required': 'Tarih alanı zorunludur.',
        },
    )

    class Meta:
        model = FinansalIslem
        fields = ['baslik', 'islem_tipi', 'kategori', 'tutar', 'tarih', 'durum', 'tekrar_tipi', 'toplam_taksit', 'mevcut_taksit']
        widgets = {
            'baslik': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Örn: Su Faturası, Kredi Kartı'}),
            'islem_tipi': forms.Select(attrs={'class': 'form-select'}),
            'kategori': forms.Select(attrs={'class': 'form-select'}),
            'tutar': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'durum': forms.Select(attrs={'class': 'form-select'}),
            'tekrar_tipi': forms.Select(attrs={'class': 'form-select'}),
            'toplam_taksit': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'placeholder': 'Boş = Süresiz (Örn: 12)'}),
            'mevcut_taksit': forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'placeholder': 'Opsiyonel (Örn: 1)'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Değişken tutarlı işlemlerde tutarın boş bırakılabilmesi için doğrulamayı clean() içinde yapıyoruz
        self.fields['tutar'].required = False

    def clean(self):
        cleaned_data = super().clean()
        tekrar_tipi = cleaned_data.get('tekrar_tipi')
        tutar = cleaned_data.get('tutar')
        mevcut_taksit = cleaned_data.get('mevcut_taksit')
        toplam_taksit = cleaned_data.get('toplam_taksit')

        if tutar is None:
            if tekrar_tipi == 'AYLIK_DEGISKEN':
                cleaned_data['tutar'] = Decimal('0.00')
            else:
                self.add_error('tutar', 'Bu alan zorunludur.')

        # Tek seferlik ve aylık değişken (süresiz) işlemlerde taksit alanlarını temizle
        if tekrar_tipi in ('TEK', 'AYLIK_DEGISKEN'):
            cleaned_data['mevcut_taksit'] = None
            cleaned_data['toplam_taksit'] = None
        else:
            if toplam_taksit and not mevcut_taksit:
                cleaned_data['mevcut_taksit'] = 1
            elif mevcut_taksit and toplam_taksit and mevcut_taksit > toplam_taksit:
                self.add_error('mevcut_taksit', 'Mevcut taksit, toplam taksitten büyük olamaz.')

        return cleaned_data


class KategoriForm(forms.ModelForm):
    class Meta:
        model = Kategori
        fields = ['isim']
        widgets = {
            'isim': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Yeni Kategori Adı'}),
        }
