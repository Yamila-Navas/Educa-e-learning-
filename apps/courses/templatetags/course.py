from django import template

register = template.Library()

@register.filter
def model_name(obj):
    '''
    Obtener el nombre del modelo de un objeto desde el template.
    '''
    try:
        return obj._meta.model_name
    except AttributeError:
        return None