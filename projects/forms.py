from django import forms

from .models import Project, PROJECT_STATUS_CHOICES

DESCRIPTION_ROWS = 5
DESCRIPTION_COLS = 40


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
        widgets = {
            "status": forms.Select(choices=PROJECT_STATUS_CHOICES),
            "description": forms.Textarea(
                attrs={"rows": DESCRIPTION_ROWS, "cols": DESCRIPTION_COLS}
            ),
        }

    def clean_github_url(self):
        url = self.cleaned_data.get("github_url")
        if url and "github.com" not in url:
            raise forms.ValidationError("Ссылка должна вести на GitHub")
        return url
