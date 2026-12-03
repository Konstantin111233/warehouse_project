from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import (
    ProductViewSet, WarehouseViewSet,
    StockLayerViewSet, StockMovementViewSet,
    ReceiveStockView, ConsumeStockView, StockBalanceView,
)

router = DefaultRouter()
router.register('products', ProductViewSet, basename='product')
router.register('warehouses', WarehouseViewSet, basename='warehouse')
router.register('layers', StockLayerViewSet, basename='layer')
router.register('movements', StockMovementViewSet, basename='movement')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('operations/receive/', ReceiveStockView.as_view(), name='receive'),
    path('operations/consume/', ConsumeStockView.as_view(), name='consume'),
    path('balance/', StockBalanceView.as_view(), name='balance'),
]