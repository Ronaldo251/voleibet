from .models import Caixa

def saldo_caixa(request):
    if request.user.is_authenticated and request.user.is_superuser:
        caixa = Caixa.carregar()
        return {'saldo_casa': caixa.saldo}
    return {}