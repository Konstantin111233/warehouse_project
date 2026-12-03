from decimal import Decimal
from django.db import transaction
from .models import StockLayer, StockMovement, Product, Warehouse


class InsufficientStockError(Exception):
    pass


@transaction.atomic
def receive_stock(product_id, warehouse_id, quantity, unit_cost, expiry_date=None, document_ref=''):
    product = Product.objects.get(id=product_id)
    warehouse = Warehouse.objects.get(id=warehouse_id)

    layer = StockLayer.objects.create(
        product=product,
        warehouse=warehouse,
        quantity=Decimal(quantity),
        unit_cost=Decimal(unit_cost),
        expiry_date=expiry_date,
        document_ref=document_ref,
    )

    StockMovement.objects.create(
        product=product,
        warehouse=warehouse,
        movement_type='IN',
        quantity=Decimal(quantity),
        unit_cost=Decimal(unit_cost),
        comment=f"Приход по документу {document_ref}" if document_ref else "Приход",
    )

    return layer


@transaction.atomic
def consume_stock(product_id, warehouse_id, quantity, method='FIFO'):
    product = Product.objects.get(id=product_id)
    warehouse = Warehouse.objects.get(id=warehouse_id)

    quantity = Decimal(quantity)

    if method == 'FIFO':
        layers = StockLayer.objects.filter(
            product=product,
            warehouse=warehouse,
            quantity__gt=0
        ).order_by('received_at')
    elif method == 'LIFO':
        layers = StockLayer.objects.filter(
            product=product,
            warehouse=warehouse,
            quantity__gt=0
        ).order_by('-received_at')
    else:
        raise ValueError("Метод должен быть FIFO или LIFO")

    remaining = quantity
    total_cost = Decimal('0.00')

    for layer in layers:
        if remaining <= 0:
            break

        take = min(remaining, layer.quantity)
        layer.quantity -= take
        layer.save(update_fields=['quantity'])

        total_cost += take * layer.unit_cost
        remaining -= take

    if remaining > 0:
        raise InsufficientStockError(
            f"Недостаточно товара {product.sku}. Не хватает: {remaining}"
        )

    StockMovement.objects.create(
        product=product,
        warehouse=warehouse,
        movement_type='OUT',
        quantity=quantity,
        unit_cost=(total_cost / quantity).quantize(Decimal('0.01')),
        comment=f"Списание по методу {method}",
    )

    return total_cost


def get_stock_balance(product_id, warehouse_id):
    layers = StockLayer.objects.filter(
        product_id=product_id,
        warehouse_id=warehouse_id,
        quantity__gt=0
    )
    total_qty = sum((l.quantity for l in layers), Decimal('0.00'))
    total_value = sum((l.quantity * l.unit_cost for l in layers), Decimal('0.00'))
    return {
        'quantity': total_qty,
        'value': total_value,
        'avg_cost': (total_value / total_qty).quantize(Decimal('0.01')) if total_qty > 0 else Decimal('0.00'),
    }