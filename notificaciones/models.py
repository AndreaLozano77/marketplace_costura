from django.db import models
from django.conf import settings
import uuid


class TipoNotificacion(models.Model):
    """
    Tipos de notificaciones del sistema
    """
    codigo = models.CharField(max_length=50, unique=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    
    # Configuración
    activo = models.BooleanField(default=True)
    permite_email = models.BooleanField(default=True)
    permite_push = models.BooleanField(default=True)
    permite_sms = models.BooleanField(default=False)
    
    # Plantillas
    plantilla_titulo = models.CharField(
        max_length=200,
        help_text='Plantilla del título con variables como {usuario}, {pedido}'
    )
    
    plantilla_mensaje = models.TextField(
        help_text='Plantilla del mensaje con variables'
    )
    
    plantilla_email = models.TextField(
        blank=True,
        help_text='Plantilla HTML para email'
    )
    
    # Configuración visual
    icono = models.CharField(max_length=50, blank=True)
    color = models.CharField(max_length=7, default='#007bff')
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Tipo de Notificación'
        verbose_name_plural = 'Tipos de Notificaciones'
        db_table = 'tipos_notificaciones'
        ordering = ['nombre']
    
    def __str__(self):
        return self.nombre


class Notificacion(models.Model):
    """
    Notificaciones enviadas a los usuarios
    """
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('enviada', 'Enviada'),
        ('leida', 'Leída'),
        ('fallida', 'Fallida'),
    ]
    
    PRIORIDAD_CHOICES = [
        ('baja', 'Baja'),
        ('media', 'Media'),
        ('alta', 'Alta'),
        ('critica', 'Crítica'),
    ]
    
    # Identificación
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Destinatario y tipo
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notificaciones'
    )
    
    tipo = models.ForeignKey(
        TipoNotificacion,
        on_delete=models.CASCADE,
        related_name='notificaciones'
    )
    
    # Contenido
    titulo = models.CharField(max_length=200)
    mensaje = models.TextField()
    
    # Configuración
    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        default='pendiente'
    )
    
    prioridad = models.CharField(
        max_length=8,
        choices=PRIORIDAD_CHOICES,
        default='media'
    )
    
    # Enlaces y acciones
    url_accion = models.URLField(
        blank=True,
        help_text='URL a la que debe dirigirse al hacer clic'
    )
    
    texto_accion = models.CharField(
        max_length=50,
        blank=True,
        help_text='Texto del botón de acción'
    )
    
    # Relaciones opcionales
    pedido_relacionado = models.ForeignKey(
        'pedidos.Pedido',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='notificaciones'
    )
    
    transaccion_relacionada = models.ForeignKey(
        'pagos.Transaccion',
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name='notificaciones'
    )
    
    # Datos adicionales
    datos_extra = models.JSONField(
        default=dict,
        blank=True,
        help_text='Datos adicionales para personalizar la notificación'
    )
    
    # Fechas
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_envio = models.DateTimeField(blank=True, null=True)
    fecha_lectura = models.DateTimeField(blank=True, null=True)
    fecha_expiracion = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        verbose_name = 'Notificación'
        verbose_name_plural = 'Notificaciones'
        db_table = 'notificaciones'
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"{self.titulo} - {self.usuario.get_full_name()}"
    
    def marcar_como_leida(self):
        """Marca la notificación como leída"""
        from django.utils import timezone
        
        if self.estado != 'leida':
            self.estado = 'leida'
            self.fecha_lectura = timezone.now()
            self.save(update_fields=['estado', 'fecha_lectura'])
    
    @property
    def esta_leida(self):
        return self.estado == 'leida'
    
    @property
    def esta_expirada(self):
        from django.utils import timezone
        
        if self.fecha_expiracion:
            return timezone.now() > self.fecha_expiracion
        return False


class PreferenciasNotificacion(models.Model):
    """
    Preferencias de notificación de cada usuario
    """
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='preferencias_notificacion'
    )
    
    # Notificaciones generales
    recibir_email = models.BooleanField(default=True)
    recibir_push = models.BooleanField(default=True)
    recibir_sms = models.BooleanField(default=False)
    
    # Notificaciones específicas
    notif_nuevo_pedido = models.BooleanField(default=True)
    notif_cambio_estado_pedido = models.BooleanField(default=True)
    notif_mensaje_nuevo = models.BooleanField(default=True)
    notif_pago_recibido = models.BooleanField(default=True)
    notif_valoracion_nueva = models.BooleanField(default=True)
    
    # Marketing y promociones
    notif_promociones = models.BooleanField(default=False)
    notif_newsletter = models.BooleanField(default=False)
    notif_recomendaciones = models.BooleanField(default=True)
    
    # Horarios de notificación
    hora_inicio = models.TimeField(
        default='08:00:00',
        help_text='Hora de inicio para recibir notificaciones'
    )
    
    hora_fin = models.TimeField(
        default='22:00:00',
        help_text='Hora de fin para recibir notificaciones'
    )
    
    # Configuración avanzada
    frecuencia_resumen = models.CharField(
        max_length=10,
        choices=[
            ('nunca', 'Nunca'),
            ('diario', 'Diario'),
            ('semanal', 'Semanal'),
        ],
        default='nunca',
        help_text='Frecuencia del resumen de actividad'
    )
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Preferencias de Notificación'
        verbose_name_plural = 'Preferencias de Notificaciones'
        db_table = 'preferencias_notificaciones'
    
    def __str__(self):
        return f"Preferencias de {self.usuario.get_full_name()}"


class HistorialNotificaciones(models.Model):
    """
    Historial de envío de notificaciones
    """
    CANAL_CHOICES = [
        ('app', 'Aplicación'),
        ('email', 'Email'),
        ('push', 'Push Notification'),
        ('sms', 'SMS'),
    ]
    
    RESULTADO_CHOICES = [
        ('exitoso', 'Exitoso'),
        ('fallido', 'Fallido'),
        ('rebotado', 'Rebotado'),
        ('spam', 'Marcado como Spam'),
    ]
    
    notificacion = models.ForeignKey(
        Notificacion,
        on_delete=models.CASCADE,
        related_name='historial_envio'
    )
    
    canal = models.CharField(
        max_length=5,
        choices=CANAL_CHOICES
    )
    
    resultado = models.CharField(
        max_length=10,
        choices=RESULTADO_CHOICES
    )
    
    # Información del proveedor
    servicio_envio = models.CharField(
        max_length=50,
        blank=True,
        help_text='Servicio utilizado para el envío (SendGrid, Twilio, etc.)'
    )
    
    id_externo = models.CharField(
        max_length=100,
        blank=True,
        help_text='ID del envío en el proveedor externo'
    )
    
    # Detalles del envío
    direccion_destino = models.CharField(
        max_length=200,
        help_text='Email, número de teléfono o ID de dispositivo'
    )
    
    mensaje_error = models.TextField(
        blank=True,
        help_text='Mensaje de error si el envío falló'
    )
    
    # Métricas
    tiempo_envio_ms = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text='Tiempo de envío en milisegundos'
    )
    
    fecha_envio = models.DateTimeField(auto_now_add=True)
    fecha_entrega = models.DateTimeField(blank=True, null=True)
    fecha_apertura = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        verbose_name = 'Historial de Notificación'
        verbose_name_plural = 'Historial de Notificaciones'
        db_table = 'historial_notificaciones'
        ordering = ['-fecha_envio']
    
    def __str__(self):
        return f"{self.notificacion.titulo} - {self.canal} - {self.resultado}"


class PlantillaNotificacion(models.Model):
    """
    Plantillas personalizables para notificaciones
    """
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    
    # Contenido de la plantilla
    asunto_email = models.CharField(max_length=200, blank=True)
    cuerpo_email_html = models.TextField(blank=True)
    cuerpo_email_texto = models.TextField(blank=True)
    
    mensaje_push = models.CharField(max_length=200, blank=True)
    mensaje_sms = models.CharField(max_length=160, blank=True)
    
    # Variables disponibles
    variables_disponibles = models.JSONField(
        default=list,
        help_text='Lista de variables disponibles para esta plantilla'
    )
    
    # Estado
    activa = models.BooleanField(default=True)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Plantilla de Notificación'
        verbose_name_plural = 'Plantillas de Notificaciones'
        db_table = 'plantillas_notificaciones'
        ordering = ['nombre']
    
    def __str__(self):
        return self.nombre