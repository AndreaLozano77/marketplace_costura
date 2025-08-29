from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
import uuid


class MetodoPago(models.Model):
    """
    Métodos de pago disponibles
    """
    nombre = models.CharField(max_length=50, unique=True)
    descripcion = models.TextField(blank=True)
    icono = models.CharField(max_length=50, blank=True)
    
    # Configuración
    activo = models.BooleanField(default=True)
    requiere_verificacion = models.BooleanField(default=False)
    comision_porcentaje = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text='Porcentaje de comisión que cobra la plataforma'
    )
    
    # Límites
    monto_minimo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    monto_maximo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True
    )
    
    orden = models.PositiveIntegerField(default=0)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Método de Pago'
        verbose_name_plural = 'Métodos de Pago'
        db_table = 'metodos_pago'
        ordering = ['orden', 'nombre']
    
    def __str__(self):
        return self.nombre


class Transaccion(models.Model):
    """
    Transacciones de pago
    """
    TIPO_TRANSACCION_CHOICES = [
        ('pago', 'Pago'),
        ('reembolso', 'Reembolso'),
        ('anticipo', 'Anticipo'),
        ('pago_final', 'Pago Final'),
        ('comision', 'Comisión'),
    ]
    
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('procesando', 'Procesando'),
        ('completada', 'Completada'),
        ('fallida', 'Fallida'),
        ('cancelada', 'Cancelada'),
        ('reembolsada', 'Reembolsada'),
    ]
    
    # Identificación
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    numero_transaccion = models.CharField(
        max_length=30,
        unique=True,
        help_text='Número único de transacción'
    )
    
    # Relaciones
    pedido = models.ForeignKey(
        'pedidos.Pedido',
        on_delete=models.PROTECT,
        related_name='transacciones'
    )
    
    usuario_pagador = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='pagos_realizados'
    )
    
    usuario_receptor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='pagos_recibidos'
    )
    
    metodo_pago = models.ForeignKey(
        MetodoPago,
        on_delete=models.PROTECT,
        related_name='transacciones'
    )
    
    # Información de la transacción
    tipo = models.CharField(
        max_length=12,
        choices=TIPO_TRANSACCION_CHOICES
    )
    
    estado = models.CharField(
        max_length=12,
        choices=ESTADO_CHOICES,
        default='pendiente'
    )
    
    # Montos
    monto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    comision = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    
    monto_neto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text='Monto que recibe el destinatario después de comisiones'
    )
    
    # Información del procesador de pagos
    id_transaccion_externa = models.CharField(
        max_length=100,
        blank=True,
        help_text='ID de la transacción en el procesador externo'
    )
    
    referencia_pago = models.CharField(
        max_length=100,
        blank=True,
        help_text='Referencia del pago (ej: número de transferencia)'
    )
    
    # Fechas
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_procesamiento = models.DateTimeField(blank=True, null=True)
    fecha_completado = models.DateTimeField(blank=True, null=True)
    
    # Información adicional
    descripcion = models.CharField(max_length=200, blank=True)
    notas = models.TextField(blank=True)
    
    # Datos del procesador (JSON para flexibilidad)
    datos_procesador = models.JSONField(
        default=dict,
        blank=True,
        help_text='Datos adicionales del procesador de pagos'
    )
    
    class Meta:
        verbose_name = 'Transacción'
        verbose_name_plural = 'Transacciones'
        db_table = 'transacciones'
        ordering = ['-fecha_creacion']
    
    def __str__(self):
        return f"Transacción {self.numero_transaccion} - ${self.monto}"
    
    def save(self, *args, **kwargs):
        if not self.numero_transaccion:
            # Generar número de transacción único
            import datetime
            now = datetime.datetime.now()
            self.numero_transaccion = f"T{now.year}{now.month:02d}{now.day:02d}{now.hour:02d}{now.minute:02d}{now.second:02d}"
        
        # Calcular monto neto
        if self.monto and self.comision is not None:
            self.monto_neto = self.monto - self.comision
        
        super().save(*args, **kwargs)


class EsquemaPago(models.Model):
    """
    Esquemas de pago para los pedidos
    """
    TIPO_ESQUEMA_CHOICES = [
        ('total', 'Pago Total'),
        ('anticipo_saldo', 'Anticipo + Saldo'),
        ('cuotas', 'Cuotas'),
    ]
    
    pedido = models.OneToOneField(
        'pedidos.Pedido',
        on_delete=models.CASCADE,
        related_name='esquema_pago'
    )
    
    tipo = models.CharField(
        max_length=15,
        choices=TIPO_ESQUEMA_CHOICES,
        default='total'
    )
    
    # Para anticipo + saldo
    porcentaje_anticipo = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text='Porcentaje de anticipo (0-100)'
    )
    
    monto_anticipo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    
    monto_saldo = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00
    )
    
    # Para cuotas
    numero_cuotas = models.PositiveIntegerField(default=1)
    
    # Estado del esquema
    anticipo_pagado = models.BooleanField(default=False)
    saldo_pagado = models.BooleanField(default=False)
    totalmente_pagado = models.BooleanField(default=False)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Esquema de Pago'
        verbose_name_plural = 'Esquemas de Pago'
        db_table = 'esquemas_pago'
    
    def __str__(self):
        return f"Esquema {self.tipo} - Pedido {self.pedido.numero_pedido}"
    
    def calcular_montos(self):
        """Calcula los montos del anticipo y saldo basado en el precio del pedido"""
        precio_total = self.pedido.precio_total
        
        if self.tipo == 'anticipo_saldo' and self.porcentaje_anticipo > 0:
            self.monto_anticipo = (precio_total * self.porcentaje_anticipo) / 100
            self.monto_saldo = precio_total - self.monto_anticipo
        else:
            self.monto_anticipo = precio_total
            self.monto_saldo = 0.00


class Cuota(models.Model):
    """
    Cuotas individuales para esquemas de pago por cuotas
    """
    esquema_pago = models.ForeignKey(
        EsquemaPago,
        on_delete=models.CASCADE,
        related_name='cuotas'
    )
    
    numero_cuota = models.PositiveIntegerField()
    monto = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    fecha_vencimiento = models.DateField()
    fecha_pago = models.DateTimeField(blank=True, null=True)
    
    pagada = models.BooleanField(default=False)
    transaccion = models.ForeignKey(
        Transaccion,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='cuota_pagada'
    )
    
    class Meta:
        verbose_name = 'Cuota'
        verbose_name_plural = 'Cuotas'
        db_table = 'cuotas'
        ordering = ['numero_cuota']
        unique_together = ['esquema_pago', 'numero_cuota']
    
    def __str__(self):
        return f"Cuota {self.numero_cuota} - ${self.monto}"


class HistorialPago(models.Model):
    """
    Historial de cambios en los pagos
    """
    transaccion = models.ForeignKey(
        Transaccion,
        on_delete=models.CASCADE,
        related_name='historial'
    )
    
    estado_anterior = models.CharField(max_length=12, blank=True)
    estado_nuevo = models.CharField(max_length=12)
    
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        help_text='Usuario que realizó el cambio'
    )
    
    comentario = models.TextField(blank=True)
    
    fecha_cambio = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Historial de Pago'
        verbose_name_plural = 'Historiales de Pago'
        db_table = 'historial_pagos'
        ordering = ['-fecha_cambio']
    
    def __str__(self):
        return f"{self.transaccion.numero_transaccion}: {self.estado_anterior} → {self.estado_nuevo}"