from decimal import Decimal
from django.core.validators import MinValueValidator
from django.db import models


class Product(models.Model):
    sku = models.CharField('Артикул', max_length=50, unique=True)
    name = models.CharField('Наименование', max_length=255)
    unit = models.CharField('Ед. изм.', max_length=20, default='шт')
    created_at = models.DateTimeField('Создан', auto_now_add=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['name']

    def __str__(self):
        return f"{self.sku} — {self.name}"


class Warehouse(models.Model):
    name = models.CharField('Название', max_length=100)
    location = models.CharField('Адрес', max_length=255, blank=True)

    class Meta:
        verbose_name = 'Склад'
        verbose_name_plural = 'Склады'
        ordering = ['name']

    def __str__(self):
        return self.name


class StockLayer(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT,
        related_name='layers', verbose_name='Товар'
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT,
        related_name='layers', verbose_name='Склад'
    )
    quantity = models.DecimalField(
        'Остаток', max_digits=15, decimal_places=3,
        validators=[MinValueValidator(Decimal('0.000'))]
    )
    unit_cost = models.DecimalField(
        'Себестоимость ед.', max_digits=15, decimal_places=2
    )
    received_at = models.DateTimeField('Дата поступления', auto_now_add=True)
    expiry_date = models.DateField('Срок годности', null=True, blank=True)
    document_ref = models.CharField('№ документа', max_length=100, blank=True)

    class Meta:
        verbose_name = 'Партия'
        verbose_name_plural = 'Партии'
        ordering = ['received_at']
        indexes = [
            models.Index(fields=['product', 'warehouse', 'received_at']),
        ]

    def __str__(self):
        return f"{self.product.sku} / {self.quantity} / {self.received_at:%Y-%m-%d}"


class StockMovement(models.Model):
    MOVEMENT_TYPES = (
        ('IN', 'Приход'),
        ('OUT', 'Расход'),
        ('ADJ', 'Корректировка'),
    )
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, verbose_name='Товар'
    )
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, verbose_name='Склад'
    )
    movement_type = models.CharField(
        'Тип', max_length=3, choices=MOVEMENT_TYPES
    )
    quantity = models.DecimalField('Количество', max_digits=15, decimal_places=3)
    unit_cost = models.DecimalField(
        'Себестоимость ед.', max_digits=15, decimal_places=2,
        null=True, blank=True
    )
    comment = models.TextField('Комментарий', blank=True)
    created_at = models.DateTimeField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'Движение'
        verbose_name_plural = 'Движения'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_movement_type_display()} {self.product.sku} {self.quantity}"