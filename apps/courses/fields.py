from django.core.exceptions import ObjectDoesNotExist
from django.db import models


class OrderField(models.PositiveIntegerField):
    """
    Campo que asigna automáticamente un orden incremental.
    """

    def __init__(self, for_fields=None, *args, **kwargs):
        """
        for_fields: campos para agrupar el orden (ej: por curso).
        """
        self.for_fields = for_fields
        super().__init__(*args, **kwargs)

    def pre_save(self, model_instance, add):
        """
        Si el campo está en None:
        - Calcula el siguiente valor disponible.
        - Filtra por for_fields si están definidos.
        - Si no hay objetos previos, empieza en 0.
        """
        if getattr(model_instance, self.attname) is None:
            try:
                qs = self.model.objects.all()
                if self.for_fields:
                    query = {field: getattr(model_instance, field) for field in self.for_fields}
                    qs = qs.filter(**query)
                last_item = qs.latest(self.attname)
                value = getattr(last_item, self.attname) + 1
            except ObjectDoesNotExist:
                value = 0
            setattr(model_instance, self.attname, value)
            return value
        return super().pre_save(model_instance, add)

