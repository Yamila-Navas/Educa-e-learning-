from django import forms
from courses.models import Course


class CourseEnrollForm(forms.Form):
    '''
    Sirve para inscribir al usuario en un curso específico sin que el usuario pueda elegirlo manualmente.
    El formulario guarda un Course oculto y permite enviarlo y validarlo de forma segura.
    ModelChoiceField = campo que permite seleccionar un objeto de la base de datos.
    '''
    course = forms.ModelChoiceField(
        queryset=Course.objects.none(),
        widget=forms.HiddenInput
    )

    def __init__ (self, *args, **kwargs):
        super(CourseEnrollForm, self).__init__(*args, **kwargs)
        self.fields['course'].queryset = Course.objects.all()