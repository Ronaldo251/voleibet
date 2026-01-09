from django.db import models
from django.contrib.auth.models import User
from django.db.models import Sum
from django.db.models.signals import post_save
from django.dispatch import receiver
from decimal import Decimal

# --- Perfil (Mantém igual) ---
class Perfil(models.Model):
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    saldo = models.DecimalField(default=1000.00, max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.usuario.username} - $ {self.saldo}"

@receiver(post_save, sender=User)
def criar_perfil_automatico(sender, instance, created, **kwargs):
    if created:
        Perfil.objects.create(usuario=instance, saldo=1000.00)

# --- NOVA ESTRUTURA ---

class Partida(models.Model):
    nome = models.CharField(max_length=50, default="Partida Amistosa")
    time_a = models.CharField(max_length=100)
    time_b = models.CharField(max_length=100)
    data_jogo = models.DateTimeField()
    finalizada = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.nome}: {self.time_a} x {self.time_b}"

class Modalidade(models.Model):
    """ Ex: Vencedor da Partida, Primeiro Ponto, Total de Sets """
    partida = models.ForeignKey(Partida, on_delete=models.CASCADE, related_name='modalidades')
    nome = models.CharField(max_length=100) # Ex: "Quem vence o 1º Set?"
    vencedora = models.ForeignKey('Opcao', on_delete=models.SET_NULL, null=True, blank=True, related_name='venceu_modalidade')

    def total_apostado(self):
        # Filtra canceladas aqui também
        total = Aposta.objects.filter(opcao__modalidade=self, cancelada=False).aggregate(Sum('valor'))['valor__sum']
        return total if total else 0

    def __str__(self):
        return f"{self.partida} - {self.nome}"

class Opcao(models.Model):
    """ Ex: Time A, Time B, Acima de 20 pontos, Abaixo de 20 pontos """
    modalidade = models.ForeignKey(Modalidade, on_delete=models.CASCADE, related_name='opcoes')
    descricao = models.CharField(max_length=100) # Ex: "Vitória Time A"

    def total_na_opcao(self):
        # ATENÇÃO: Adicionei filter(cancelada=False)
        total = self.apostas.filter(cancelada=False).aggregate(Sum('valor'))['valor__sum']
        return total if total else 0

    def odd_atual(self):
        # 1. Pega o total apostado na modalidade inteira
        pool_bruto = self.modalidade.total_apostado()
        
        # 2. Pega o total apostado SÓ nesta opção
        pool_opcao = self.total_na_opcao()
        
        if pool_opcao == 0: return 1.0 
        
        # 3. APLICA A TAXA DA CASA (5%)
        # O dinheiro disponível para prêmios é 95% do bruto
        pool_liquido = pool_bruto * Decimal('0.95') 
        
        # 4. Calcula a Odd baseada no líquido
        return round(pool_liquido / pool_opcao, 2)

    def __str__(self):
        return f"{self.descricao} (Odd: {self.odd_atual()})"

class Aposta(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    opcao = models.ForeignKey(Opcao, on_delete=models.CASCADE, related_name='apostas')
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    ganhou = models.BooleanField(default=False)
    
    # NOVOS CAMPOS
    cancelada = models.BooleanField(default=False)
    odd_na_epoca = models.DecimalField(max_digits=5, decimal_places=2, default=1.0) # Salva a odd do momento
    data_aposta = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Se for aposta nova, grava a odd do momento automaticamente
        if not self.id and not self.odd_na_epoca > 1.0:
            self.odd_na_epoca = self.opcao.odd_atual()
        super().save(*args, **kwargs)

    # O ALGORITMO DE REEMBOLSO (Cashout)
    @property
    def valor_reembolso(self):
        taxa_casa = Decimal('0.15') # 15% de taxa fixa (punição)
        odd_atual = self.opcao.odd_atual()
        
        # Lógica: Se a odd atual é maior que a da época, a aposta desvalorizou.
        # Se a odd atual é menor, a aposta valorizou, mas limitamos a 1 (não damos lucro no cancelamento)
        fator_mercado = self.odd_na_epoca / odd_atual
        
        if fator_mercado > 1:
            fator_mercado = 1 # Cap para não lucrar cancelando
            
        reembolso = self.valor * fator_mercado * (1 - taxa_casa)
        return round(reembolso, 2)
    @property
    def retorno_estimado(self):
        """Calcula quanto o usuário ganha se a aposta bater AGORA"""
        odd_momento = self.opcao.odd_atual()
        return round(self.valor * odd_momento, 2)
    def __str__(self):
        status = " (CANCELADA)" if self.cancelada else ""
        return f"{self.usuario} - {self.valor}{status}"
    
class Caixa(models.Model):
    saldo = models.DecimalField(default=0.00, max_digits=12, decimal_places=2)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Caixa da Casa: $ {self.saldo}"

    # Método estático para facilitar o acesso sem criar instancias toda hora
    @classmethod
    def carregar(cls):
        obj, created = cls.objects.get_or_create(pk=1) # Sempre pega o ID 1
        return obj

    @classmethod
    def depositar(cls, valor):
        caixa = cls.carregar()
        caixa.saldo += valor
        caixa.save()