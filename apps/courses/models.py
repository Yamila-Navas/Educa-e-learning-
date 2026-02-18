from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.template.loader import render_to_string
from django.contrib.auth.models import User
from django.db import models
from .fields import OrderField


'''
Campos comunes → abstract
Entidad distinta → multi-table
Otra forma de usar lo mismo → proxy
'''

class Subject(models.Model):
    """
    Representa una temática o categoría general.
    Ej: Programación, Diseño, Marketing.
    Se usa para agrupar cursos.
    """
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)

    class Meta:
        ordering = ['title']

    def __str__(self):
        return self.title


        
class Course(models.Model):
    """
    Representa un curso creado por un usuario.
    Pertenece a un Subject y contiene módulos.
    """
    owner = models.ForeignKey(
        User,
        related_name='courses_created',
        on_delete=models.CASCADE
    )
    subject = models.ForeignKey(
        Subject,
        related_name='courses',
        on_delete=models.CASCADE
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    overview = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    students = models.ManyToManyField(User, related_name='courses_joined', blank=True)

    class Meta:
        ordering = ['-created']

    def __str__(self):
        return self.title

    
    
class Module(models.Model):
    """
    Representa una unidad o sección dentro de un curso.
    Un curso puede tener varios módulos.
    """
    course = models.ForeignKey(
        Course,
        related_name='modules',
        on_delete=models.CASCADE
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    order = OrderField(blank=True, for_fields=['course'])

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'{self.order}. {self.title}'
    


class Content(models.Model):
    """
    Modelo intermedio que representa un contenido genérico dentro de un módulo.
    Permite asociar distintos tipos de contenido (texto, video, archivo, etc.)
    usando una GenericForeignKey.
    """

    module = models.ForeignKey(Module, related_name='contents', on_delete=models.CASCADE)
    content_type = models.ForeignKey(
        ContentType, on_delete=models.CASCADE, 
        limit_choices_to={'model__in':('text', 'video', 'image', 'file')})
    # Indica el tipo de modelo del contenido asociado
    # (por ejemplo: Text, Video, File).
    # Django lo gestiona a través de la tabla django_content_type.

    object_id = models.PositiveIntegerField()
    # Almacena el ID del objeto real del contenido
    # (por ejemplo, el id de un Text o un Video).

    item = GenericForeignKey('content_type', 'object_id')
    # Relación genérica que combina content_type y object_id.
    # Permite acceder directamente al objeto real del contenido
    # sin importar su tipo:
    # content.item -> Text | Video | File

    order = OrderField(blank=True, for_fields=['module'])

    class Meta:
        ordering = ['order']



class ItemBase(models.Model):
    """
    Modelo base abstracto para distintos tipos de contenido.
    No crea tabla en la base de datos.
    Define los campos comunes a todos los contenidos.

    abstract = True
    Indica que es un modelo abstracto
    """
    owner = models.ForeignKey(User, related_name='%(class)s_related', on_delete=models.CASCADE)
    title = models.CharField(max_length=250)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    def __str__(self):
        return self.title
    
    def render(self):
        return render_to_string(f'courses/content/{self._meta.model_name}.html',{'item': self})



class Text(ItemBase):
    """
    Contenido de tipo texto.
    Hereda los campos comunes de ItemBase.
    """
    content = models.TextField()



class File(ItemBase):
    """
    Contenido de tipo archivo (PDF, DOC, etc).
    """
    file = models.FileField(upload_to='files')


class Image(ItemBase):
    """
    Contenido de tipo imagen.
    """
    file = models.FileField(upload_to='images')


class Video(ItemBase):
    """
    Contenido de tipo video externo.
    """
    url = models.URLField()