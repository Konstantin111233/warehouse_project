from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .models import Product, Warehouse, StockLayer, StockMovement
from .serializers import (
    ProductSerializer, WarehouseSerializer,
    StockLayerSerializer, StockMovementSerializer,
    ReceiveStockSerializer, ConsumeStockSerializer,
)
from .services import receive_stock, consume_stock, get_stock_balance, InsufficientStockError


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]


class WarehouseViewSet(viewsets.ModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
    permission_classes = [IsAuthenticated]


class StockLayerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockLayer.objects.all()
    serializer_class = StockLayerSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['product', 'warehouse']

    def get_queryset(self):
        qs = super().get_queryset()
        product_id = self.request.query_params.get('product')
        warehouse_id = self.request.query_params.get('warehouse')
        only_positive = self.request.query_params.get('only_positive')

        if product_id:
            qs = qs.filter(product_id=product_id)
        if warehouse_id:
            qs = qs.filter(warehouse_id=warehouse_id)
        if only_positive == 'true':
            qs = qs.filter(quantity__gt=0)
        return qs


class StockMovementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockMovement.objects.all()
    serializer_class = StockMovementSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        product_id = self.request.query_params.get('product')
        warehouse_id = self.request.query_params.get('warehouse')
        movement_type = self.request.query_params.get('type')

        if product_id:
            qs = qs.filter(product_id=product_id)
        if warehouse_id:
            qs = qs.filter(warehouse_id=warehouse_id)
        if movement_type:
            qs = qs.filter(movement_type=movement_type)
        return qs


class ReceiveStockView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ReceiveStockSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            layer = receive_stock(
                product_id=data['product_id'],
                warehouse_id=data['warehouse_id'],
                quantity=data['quantity'],
                unit_cost=data['unit_cost'],
                expiry_date=data.get('expiry_date'),
                document_ref=data.get('document_ref', ''),
            )
            return Response(StockLayerSerializer(layer).data, status=status.HTTP_201_CREATED)
        except Product.DoesNotExist:
            return Response({'error': 'Товар не найден'}, status=status.HTTP_404_NOT_FOUND)
        except Warehouse.DoesNotExist:
            return Response({'error': 'Склад не найден'}, status=status.HTTP_404_NOT_FOUND)


class ConsumeStockView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ConsumeStockSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        try:
            total_cost = consume_stock(
                product_id=data['product_id'],
                warehouse_id=data['warehouse_id'],
                quantity=data['quantity'],
                method=data['method'],
            )
            return Response({
                'status': 'ok',
                'method': data['method'],
                'quantity': str(data['quantity']),
                'total_cost': str(total_cost),
            })
        except InsufficientStockError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Product.DoesNotExist:
            return Response({'error': 'Товар не найден'}, status=status.HTTP_404_NOT_FOUND)
        except Warehouse.DoesNotExist:
            return Response({'error': 'Склад не найден'}, status=status.HTTP_404_NOT_FOUND)


class StockBalanceView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        product_id = request.query_params.get('product')
        warehouse_id = request.query_params.get('warehouse')

        if not product_id or not warehouse_id:
            return Response(
                {'error': 'Нужны параметры product и warehouse'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            product_id = int(product_id)
            warehouse_id = int(warehouse_id)
        except ValueError:
            return Response(
                {'error': 'Параметры product и warehouse должны быть целыми числами'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not Product.objects.filter(pk=product_id).exists():
            return Response({'error': 'Товар не найден'}, status=status.HTTP_404_NOT_FOUND)
        if not Warehouse.objects.filter(pk=warehouse_id).exists():
            return Response({'error': 'Склад не найден'}, status=status.HTTP_404_NOT_FOUND)

        balance = get_stock_balance(product_id, warehouse_id)
        return Response({
            'product_id': product_id,
            'warehouse_id': warehouse_id,
            'quantity': str(balance['quantity']),
            'value': str(balance['value']),
            'avg_cost': str(balance['avg_cost']),
        })
