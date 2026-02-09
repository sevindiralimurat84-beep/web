"""
Yönetim paneli için özel formlar.
"""
from django import forms
from .models import SiteSettings


class SiteSettingsForm(forms.ModelForm):
    """Site Ayarları formu. E-posta şifresi boş bırakılırsa mevcut şifre korunur."""

    class Meta:
        model = SiteSettings
        exclude = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email_host_password'].required = False
        self.fields['email_host_password'].widget = forms.PasswordInput(
            attrs={'class': 'form-control', 'autocomplete': 'new-password'},
            render_value=False,
        )
        if self.instance and self.instance.pk:
            self.fields['email_host_password'].help_text = 'Değiştirmek için yeni şifre yazın; boş bırakırsanız mevcut şifre kalır.'

    def save(self, commit=True):
        # Şifre boş gönderilmişse (alan formda gizli olduğu için) mevcut şifreyi cleaned_data'ya koy;
        # böylece super().save() boş yazmaz, şifre asla silinmez.
        if not self.cleaned_data.get('email_host_password') and self.instance and self.instance.pk:
            self.cleaned_data = self.cleaned_data.copy()
            try:
                current = SiteSettings.objects.get(pk=self.instance.pk)
                self.cleaned_data['email_host_password'] = current.email_host_password or ''
            except SiteSettings.DoesNotExist:
                pass
        return super().save(commit=commit)
