from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings
import uuid


class CategoriaServicio(models.Model):
    """
    Categorías de servicios de costura
    """
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    icono = models.CharField(
        max_length=50,
        blank=True,
        help_text='Clase CSS para el icono'
    )
    activa = models.BooleanField(default=True)
    orden = models.PositiveIntegerField(default=0)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Categoría de Servicio'
        verbose_name_plural = 'Categorías de Servicios'
        db_table = 'categorias_servicios'
        ordering = ['orden', 'nombre']
    
    def __str__(self):
        return self.nombre


class ServiciosCostura(models.Model):
    """
    Servicios que ofrecen los proveedores de costura
    """
    TIPO_SERVICIO_CHOICES = [
        ('arreglo', 'Arreglo'),
        ('confeccion', 'Confección'),
        ('diseño', 'Diseño'),
        ('bordado', 'Bordado'),
        ('patronaje', 'Patronaje'),
        ('otro', 'Otro'),
    ]
    
    ESTADO_CHOICES = [
        ('borrador', 'Borrador'),
        ('activo', 'Activo'),
        ('pausado', 'Pausado'),
        ('inactivo', 'Inactivo'),
    ]
    
    DIFICULTAD_CHOICES = [
        ('basica', 'Básica'),
        ('intermedia', 'Intermedia'),
        ('avanzada', 'Avanzada'),
    ]
    
    # Identificación
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    proveedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='servicios'
    )
    
    # Información básica
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    categoria = models.ForeignKey(
        CategoriaServicio,
        on_delete=models.PROTECT,
        related_name='servicios'
    )
    tipo_servicio = models.CharField(
        max_length=15,
        choices=TIPO_SERVICIO_CHOICES
    )
    
    # Detalles del servicio
    dificultad = models.CharField(
        max_length=12,
        choices=DIFICULTAD_CHOICES,
        default='basica'
    )
    
    tiempo_estimado = models.PositiveIntegerField(
        help_text='Tiempo estimado en horas'
    )
    
    # Precios
    precio_base = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    precio_por_hora = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)]
    )
    
    # Estado y disponibilidad
    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        default='borrador'
    )
    
    disponible = models.BooleanField(default=True)
    acepta_urgentes = models.BooleanField(default=False)
    recargo_urgente = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text='Porcentaje de recargo por urgencia'
    )
    
    # Materiales y herramientas
    incluye_materiales = models.BooleanField(default=False)
    materiales_descripcion = models.TextField(
        blank=True,
        help_text='Descripción de los materiales incluidos/necesarios'
    )
    
    # Imágenes y portfolio
    imagen_principal = models.ImageField(
        upload_to='servicios/',
        help_text='Imagen principal del servicio'
    )
    
    # Ubicación (si el servicio requiere presencia física)
    requiere_presencial = models.BooleanField(default=True)
    servicio_domicilio = models.BooleanField(default=False)
    recargo_domicilio = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0.00
    )
    
    # Estadísticas
    veces_contratado = models.PositiveIntegerField(default=0)
    calificacion_promedio = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    
    # Tags para búsqueda
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text='Tags para facilitar la búsqueda'
    )
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Servicio de Costura'
        verbose_name_plural = 'Servicios de Costura'
        db_table = 'servicios_costura'
        ordering = ['-fecha_actualizacion']
    
    def __str__(self):
        return f"{self.titulo} - {self.proveedor.get_full_name()}"
    
    @property
    def precio_final(self):
        """Precio base más posibles recargos"""
        precio = self.precio_base
        return precio
    
    def incrementar_contrataciones(self):
        """Incrementa el contador de veces contratado"""
        self.veces_contratado += 1
        self.save(update_fields=['veces_contratado'])


class ImagenServicio(models.Model):
    """
    Imágenes adicionales para los servicios
    """
    servicio = models.ForeignKey(
        ServiciosCostura,
        on_delete=models.CASCADE,
        related_name='imagenes'
    )
    
    imagen = models.ImageField(upload_to='servicios/galeria/')
    descripcion = models.CharField(max_length=200, blank=True)
    orden = models.PositiveIntegerField(default=0)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Imagen de Servicio'
        verbose_name_plural = 'Imágenes de Servicios'
        db_table = 'imagenes_servicios'
        ordering = ['orden', 'fecha_creacion']
    
    def __str__(self):
        return f"Imagen de {self.servicio.titulo}"


class FavoritoServicio(models.Model):
    """
    Servicios marcados como favoritos por los usuarios
    """
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='servicios_favoritos'
    )
    
    servicio = models.ForeignKey(
        ServiciosCostura,
        on_delete=models.CASCADE,
        related_name='favoritos'
    )
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Servicio Favorito'
        verbose_name_plural = 'Servicios Favoritos'
        db_table = 'favoritos_servicios'
        unique_together = ['usuario', 'servicio']
    
    def __str__(self):
        return f"{self.usuario.username} - {self.servicio.titulo}"