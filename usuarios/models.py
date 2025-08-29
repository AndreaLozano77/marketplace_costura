from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import RegexValidator
from PIL import Image

class Usuario(AbstractUser):
    """
    Modelo de usuario personalizado para el marketplace de costura
    """
    
    TIPO_USUARIO_CHOICES = [
        ('cliente', 'Cliente'),
        ('proveedor', 'Proveedor'),
        ('admin', 'Administrador'),
    ]
    
    # Campos básicos adicionales
    telefono = models.CharField(
        max_length=15,
        validators=[RegexValidator(
            regex=r'^\+?1?\d{9,15}$',
            message="El teléfono debe estar en formato: '+999999999'. Hasta 15 dígitos."
        )],
        blank=True,
        null=True
    )
    
    tipo_usuario = models.CharField(
        max_length=10,
        choices=TIPO_USUARIO_CHOICES,
        default='cliente'
    )
    
    fecha_nacimiento = models.DateField(blank=True, null=True)
    
    # Avatar del usuario
    avatar = models.ImageField(
        upload_to='avatares/',
        blank=True,
        null=True,
        help_text='Imagen de perfil del usuario'
    )
    
    # Información adicional
    biografia = models.TextField(
        max_length=500,
        blank=True,
        help_text='Descripción corta del usuario'
    )
    
    # Campos de verificación
    telefono_verificado = models.BooleanField(default=False)
    email_verificado = models.BooleanField(default=False)
    
    # Campos de seguimiento
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        db_table = 'usuarios'
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.username})"
    
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        
        # Redimensionar avatar si existe
        if self.avatar:
            img = Image.open(self.avatar.path)
            if img.height > 300 or img.width > 300:
                output_size = (300, 300)
                img.thumbnail(output_size)
                img.save(self.avatar.path)


class PerfilProveedor(models.Model):
    """
    Perfil extendido para usuarios proveedores (costureras, sastres, diseñadores, etc.)
    """
    TIPO_PROVEEDOR_CHOICES = [
        ('costurera', 'Costurera'),
        ('sastre', 'Sastre'),
        ('diseñador', 'Diseñador de Moda'),
        ('patronista', 'Patronista'),
        ('bordadora', 'Bordadora'),
        ('tapicero', 'Tapicero'),
        ('modista', 'Modista'),
        ('otro', 'Otro'),
    ]
    
    usuario = models.OneToOneField(
        Usuario,
        on_delete=models.CASCADE,
        related_name='perfil_proveedor'
    )
    
    # Tipo de proveedor
    tipo_proveedor = models.CharField(
        max_length=15,
        choices=TIPO_PROVEEDOR_CHOICES,
        help_text='Tipo de especialista en costura'
    )
    
    # Información profesional
    años_experiencia = models.PositiveIntegerField(
        default=0,
        help_text='Años de experiencia en el área'
    )
    
    especialidades = models.JSONField(
        default=list,
        blank=True,
        help_text='Lista de especialidades específicas'
    )
    
    # Precios base
    precio_hora = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        blank=True,
        null=True,
        help_text='Precio por hora de trabajo'
    )
    
    # Disponibilidad
    disponible = models.BooleanField(default=True)
    horario_atencion = models.JSONField(
        default=dict,
        blank=True,
        help_text='Horarios de atención por día de la semana'
    )
    
    # Verificación profesional
    verificado = models.BooleanField(default=False)
    fecha_verificacion = models.DateTimeField(blank=True, null=True)
    
    # Estadísticas
    trabajos_completados = models.PositiveIntegerField(default=0)
    calificacion_promedio = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Perfil de Proveedor'
        verbose_name_plural = 'Perfiles de Proveedores'
        db_table = 'perfiles_proveedores'
    
    def __str__(self):
        return f"Proveedor: {self.usuario.get_full_name()} ({self.get_tipo_proveedor_display()})"