from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
import uuid


class Pedido(models.Model):
    """
    Pedidos realizados por los clientes
    """
    ESTADO_CHOICES = [
        ('borrador', 'Borrador'),
        ('enviado', 'Enviado'),
        ('aceptado', 'Aceptado'),
        ('en_progreso', 'En Progreso'),
        ('completado', 'Completado'),
        ('cancelado', 'Cancelado'),
        ('rechazado', 'Rechazado'),
    ]
    
    PRIORIDAD_CHOICES = [
        ('normal', 'Normal'),
        ('urgente', 'Urgente'),
        ('muy_urgente', 'Muy Urgente'),
    ]
    
    # Identificación
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    numero_pedido = models.CharField(
        max_length=20,
        unique=True,
        help_text='Número único del pedido'
    )
    
    # Partes involucradas
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pedidos_realizados'
    )
    
    proveedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pedidos_recibidos'
    )
    
    servicio = models.ForeignKey(
        'productos.ServiciosCostura',
        on_delete=models.PROTECT,
        related_name='pedidos'
    )
    
    # Información del pedido
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField(
        help_text='Descripción detallada del trabajo solicitado'
    )
    
    especificaciones = models.JSONField(
        default=dict,
        blank=True,
        help_text='Especificaciones técnicas adicionales'
    )
    
    # Prioridad y fechas
    prioridad = models.CharField(
        max_length=12,
        choices=PRIORIDAD_CHOICES,
        default='normal'
    )
    
    fecha_limite = models.DateTimeField(
        blank=True,
        null=True,
        help_text='Fecha límite para completar el trabajo'
    )
    
    fecha_inicio_estimada = models.DateTimeField(
        blank=True,
        null=True
    )
    
    fecha_entrega_estimada = models.DateTimeField(
        blank=True,
        null=True
    )
    
    # Estado y seguimiento
    estado = models.CharField(
        max_length=12,
        choices=ESTADO_CHOICES,
        default='borrador'
    )
    
    # Precios
    precio_acordado = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    precio_materiales = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)]
    )
    
    precio_adicional = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)]
    )
    
    # Ubicación y entrega
    direccion_recogida = models.ForeignKey(
        'ubicaciones.Direccion',
        on_delete=models.PROTECT,
        related_name='pedidos_recogida',
        blank=True,
        null=True
    )
    
    direccion_entrega = models.ForeignKey(
        'ubicaciones.Direccion',
        on_delete=models.PROTECT,
        related_name='pedidos_entrega'
    )
    
    requiere_domicilio = models.BooleanField(default=False)
    costo_domicilio = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        default=0.00
    )
    
    # Archivos adjuntos
    archivo_referencia = models.FileField(
        upload_to='pedidos/referencias/',
        blank=True,
        null=True,
        help_text='Archivo con referencias, patrones o especificaciones'
    )
    
    # Notas y comunicación
    notas_cliente = models.TextField(
        blank=True,
        help_text='Notas adicionales del cliente'
    )
    
    notas_proveedor = models.TextField(
        blank=True,
        help_text='Notas del proveedor'
    )
    
    # Fechas importantes
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_aceptacion = models.DateTimeField(blank=True, null=True)
    fecha_inicio = models.DateTimeField(blank=True, null=True)
    fecha_completado = models.DateTimeField(blank=True, null=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Pedido'
        verbose_name_plural = 'Pedidos'
        db_table = 'pedidos'
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Pedido {self.numero_pedido} - {self.titulo}"
    
    @property
    def precio_total(self):
        """Precio total del pedido incluyendo todos los adicionales"""
        return (
            self.precio_acordado + 
            self.precio_materiales + 
            self.precio_adicional + 
            self.costo_domicilio
        )
    
    def save(self, *args, **kwargs):
        if not self.numero_pedido:
            # Generar número de pedido único
            import datetime
            now = datetime.datetime.now()
            self.numero_pedido = f"P{now.year}{now.month:02d}{now.day:02d}{now.hour:02d}{now.minute:02d}"
        
        super().save(*args, **kwargs)


class SeguimientoPedido(models.Model):
    """
    Historial de cambios de estado del pedido
    """
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name='seguimiento'
    )
    
    estado_anterior = models.CharField(max_length=12, blank=True)
    estado_nuevo = models.CharField(max_length=12)
    
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        help_text='Usuario que realizó el cambio'
    )
    
    comentario = models.TextField(
        blank=True,
        help_text='Comentario sobre el cambio de estado'
    )
    
    fecha_cambio = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Seguimiento de Pedido'
        verbose_name_plural = 'Seguimientos de Pedidos'
        db_table = 'seguimiento_pedidos'
        ordering = ['-fecha_cambio']
    
    def __str__(self):
        return f"{self.pedido.numero_pedido}: {self.estado_anterior} → {self.estado_nuevo}"


class ImagenPedido(models.Model):
    """
    Imágenes relacionadas con el pedido (referencias, progreso, resultado final)
    """
    TIPO_IMAGEN_CHOICES = [
        ('referencia', 'Referencia'),
        ('progreso', 'Progreso'),
        ('resultado', 'Resultado Final'),
        ('problema', 'Problema'),
    ]
    
    pedido = models.ForeignKey(
        Pedido,
        on_delete=models.CASCADE,
        related_name='imagenes'
    )
    
    imagen = models.ImageField(upload_to='pedidos/imagenes/')
    tipo = models.CharField(
        max_length=12,
        choices=TIPO_IMAGEN_CHOICES,
        default='referencia'
    )
    
    descripcion = models.CharField(max_length=200, blank=True)
    
    subido_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    
    fecha_subida = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Imagen de Pedido'
        verbose_name_plural = 'Imágenes de Pedidos'
        db_table = 'imagenes_pedidos'
        ordering = ['-fecha_subida']
    
    def __str__(self):
        return f"Imagen {self.tipo} - {self.pedido.numero_pedido}"


class Cotizacion(models.Model):
    """
    Cotizaciones enviadas por el proveedor al cliente
    """
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('aceptada', 'Aceptada'),
        ('rechazada', 'Rechazada'),
        ('expirada', 'Expirada'),
    ]
    
    # Identificación
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Partes involucradas
    proveedor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cotizaciones_enviadas'
    )
    
    cliente = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cotizaciones_recibidas'
    )
    
    servicio = models.ForeignKey(
        'productos.ServiciosCostura',
        on_delete=models.CASCADE,
        related_name='cotizaciones'
    )
    
    # Información de la cotización
    descripcion_trabajo = models.TextField()
    precio_propuesto = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    tiempo_estimado_dias = models.PositiveIntegerField()
    incluye_materiales = models.BooleanField(default=False)
    precio_materiales = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    
    # Estado y fechas
    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        default='pendiente'
    )
    
    fecha_expiracion = models.DateTimeField()
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_respuesta = models.DateTimeField(blank=True, null=True)
    
    # Notas adicionales
    notas = models.TextField(blank=True)
    
    class Meta:
        verbose_name = 'Cotización'
        verbose_name_plural = 'Cotizaciones'
        db_table = 'cotizaciones'
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Cotización de {self.proveedor.get_full_name()} - ${self.precio_propuesto}"
    
    @property
    def precio_total(self):
        return self.precio_propuesto + self.precio_materiales
    
    @property
    def esta_vigente(self):
        from django.utils import timezone
        return timezone.now() < self.fecha_expiracion and self.estado == 'pendiente'