from django.contrib import admin
from .models import Product, Warehouse, StockLayer, StockMovement


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('sku', 'name', 'unit')
    search_fields = ('sku', 'name')


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name', 'location')


@admin.register(StockLayer)
class StockLayerAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'quantity', 'unit_cost', 'received_at')
    list_filter = ('warehouse', 'product')
    search_fields = ('product__sku', 'product__name')


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'movement_type', 'product', 'quantity', 'unit_cost')
    list_filter = ('movement_type', 'warehouse')
    date_hierarchy = 'created_at'