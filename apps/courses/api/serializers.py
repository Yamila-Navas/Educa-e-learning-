from django.db.models import Count
from rest_framework import serializers
from courses.models import Subject, Course, Module, Content


class SubjectSerializer(serializers.ModelSerializer):
    '''
    Serializador de materias
    '''
    total_courses = serializers.IntegerField()
    popular_courses = serializers.SerializerMethodField()
    
    def get_popular_courses(self, obj):
        '''
        obtener cursos populares: los que mas alumnos tienen inscriptos
        '''
        courses = obj.courses.annotate(
            total_students=Count('students')
        ).order_by('-total_students')[:3]
        return [f'{c.title} ({c.total_students} students)' for c in courses if c.total_students != 0]

    class Meta:
        model = Subject
        fields = ['id', 'title', 'slug', 'total_courses', 'popular_courses']




class ModuleSerializer(serializers.ModelSerializer):
    '''
    Serializador de modulos de cada curso
    '''
    class Meta:
        model = Module
        fields = ['order', 'title', 'description']
    


class CourseSerializer(serializers.ModelSerializer):
    '''
    Serializador de cursos
    Campos relacionados:
    serializers.StringRelatedField -> Solo lectura (metodo str del modelo)
    ModuleSerializer -> Serializador anidado
    '''
    modules = ModuleSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'subject', 'title', 'slug', 'overview', 'created', 'owner', 'modules']



class ItemRelatedField(serializers.RelatedField):
    """
    Campo personalizado para serializar el objeto relacionado a Content.item.
    Content usa GenericForeignKey, por lo que 'item' puede ser distintos modelos
    (Text, Video, Image, File, etc). Cada uno implementa render().
    Este campo llama a render() y devuelve su resultado en el JSON.
    """
    def to_representation(self, value):
        """
        Convierte el objeto relacionado en su representación JSON.
        value → objeto real (Text, Video, Image, etc)
        render() → devuelve el contenido listo para mostrar
        """
        return value.render()



class ContentSerializer(serializers.ModelSerializer):
    """
    Serializer del modelo Content.
    Reemplaza el campo 'item' por ItemRelatedField para mostrar
    el contenido real en vez del ID del objeto relacionado.
    """
    item = ItemRelatedField(read_only=True)

    class Meta:
        model = Content
        fields = ['order', 'item'] # (order → posición dentro del módulo - item → contenido renderizado)



class ModuleWithContentsSerializer(serializers.ModelSerializer):
    """
    Serializer del modelo Module incluyendo sus contenidos.
    Usa ContentSerializer para serializar todos los contenidos del módulo.
    """
    contents = ContentSerializer(many=True)

    class Meta:
        model = Module
        fields = ['order', 'title', 'description', 'contents']



class CourseWithContentsSerializer(serializers.ModelSerializer):
    """
    Serializer completo del modelo Course incluyendo módulos y contenidos.

    Estructura jerárquica:
    Course
        └── Modules
                └── Contents
                        └── Item (renderizado)
    """
    modules = ModuleWithContentsSerializer(many=True)

    class Meta:
        model = Course
        fields = [
            'id',        # identificador del curso
            'subject',   # categoría / tema
            'title',     # título del curso
            'slug',      # identificador URL
            'overview',  # resumen
            'created',   # fecha creación
            'owner',     # creador
            'modules'    # módulos con contenidos anidados
        ]
