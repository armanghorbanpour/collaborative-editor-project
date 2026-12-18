from django import forms
from .models import Room

class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ["name", "is_private"]
        labels = {"name": "Room name", "is_private": "Private room"}
        widgets = {"name": forms.TextInput(attrs={"placeholder": "e.g. practice-project"})}
