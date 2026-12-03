from decimal import Decimal

from rest_framework import serializers
from .models import Product, Warehouse, StockLayer, StockMovement


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'sku', 'name', 'unit']


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = ['id', 'name', 'location']


class StockLayerSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)

    class Meta:
        model = StockLayer
        fields = [
            'id', 'product', 'product_sku', 'product_name',
            'warehouse', 'warehouse_name',
            'quantity', 'unit_cost', 'received_at',
            'expiry_date', 'document_ref',
        ]


class StockMovementSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source='product.sku', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.name', read_only=True)
    movement_type_display = serializers.CharField(source='get_movement_type_display', read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            'id', 'product', 'product_sku', 'product_name',
            'warehouse', 'warehouse_name',
            'movement_type', 'movement_type_display',
            'quantity', 'unit_cost', 'comment', 'created_at',
        ]


class ReceiveStockSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    warehouse_id = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=15, decimal_places=3, min_value=Decimal('0.001'))
    unit_cost = serializers.DecimalField(max_digits=15, decimal_places=2)
    expiry_date = serializers.DateField(required=False, allow_null=True)
    document_ref = serializers.CharField(required=False, allow_blank=True, default='')


class ConsumeStockSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    warehouse_id = serializers.IntegerField()
    quantity = serializers.DecimalField(max_digits=15, decimal_places=3, min_value=Decimal('0.001'))
    method = serializers.ChoiceField(choices=['FIFO', 'LIFO'], default='FIFO')
