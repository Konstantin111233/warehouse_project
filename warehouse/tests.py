from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Product, StockLayer, StockMovement, Warehouse


class StockValidationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='operator')
        cls.product = Product.objects.create(sku='TEST-01', name='Товар')
        cls.warehouse = Warehouse.objects.create(name='Склад')
        cls.layer = StockLayer.objects.create(
            product=cls.product, warehouse=cls.warehouse,
            quantity=Decimal('1.000'), unit_cost=Decimal('100.00'),
        )

    def setUp(self):
        self.client.force_authenticate(self.user)
        self.payload = {'product_id': self.product.pk, 'warehouse_id': self.warehouse.pk}

    def test_receive_rejects_nonpositive_quantity_without_writing(self):
        for quantity in ('0.000', '-1.000'):
            with self.subTest(quantity=quantity):
                response = self.client.post(reverse('receive'), {
                    **self.payload, 'quantity': quantity, 'unit_cost': '100.00',
                }, format='json')
                self.assertEqual(response.status_code, 400)
                self.assertIn('quantity', response.data)
                self.assertEqual(StockLayer.objects.count(), 1)
                self.assertFalse(StockMovement.objects.exists())

    def test_consume_rejects_nonpositive_quantity_without_writing(self):
        self.client.raise_request_exception = False
        for quantity in ('0.000', '-1.000'):
            with self.subTest(quantity=quantity):
                response = self.client.post(reverse('consume'), {
                    **self.payload, 'quantity': quantity,
                }, format='json')
                self.assertEqual(response.status_code, 400)
                self.assertIn('quantity', response.data)
                self.layer.refresh_from_db()
                self.assertEqual(self.layer.quantity, Decimal('1.000'))
                self.assertFalse(StockMovement.objects.exists())

    def test_balance_distinguishes_unknown_references_and_empty_stock(self):
        empty = Warehouse.objects.create(name='Пустой склад')
        response = self.client.get(reverse('balance'), {
            'product': self.product.pk, 'warehouse': empty.pk,
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Decimal(response.data['quantity']), Decimal('0'))
        for params in (
            {'product': self.product.pk + 100, 'warehouse': self.warehouse.pk},
            {'product': self.product.pk, 'warehouse': empty.pk + 100},
        ):
            with self.subTest(params=params):
                self.assertEqual(self.client.get(reverse('balance'), params).status_code, 404)

    def test_receive_and_consume_allow_smallest_positive_quantity(self):
        response = self.client.post(reverse('receive'), {
            **self.payload, 'quantity': '0.001', 'unit_cost': '100.00',
        }, format='json')
        self.assertEqual(response.status_code, 201)
        response = self.client.post(reverse('consume'), {
            **self.payload, 'quantity': '0.001', 'method': 'LIFO',
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Decimal(response.data['total_cost']), Decimal('0.10'))
