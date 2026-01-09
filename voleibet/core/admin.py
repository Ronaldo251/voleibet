from django.contrib import admin
from .models import Partida, Modalidade, Opcao, Aposta, Perfil

# Ação mágica para pagar a galera
@admin.action(description='Finalizar Partida e Pagar Apostas')
def finalizar_partida(modeladmin, request, queryset):
    for partida in queryset:
        if partida.finalizada or not partida.vencedor:
            continue # Pula se já finalizou ou não tem vencedor definido
            
        # Define a odd final baseada em quem ganhou
        odd_final = partida.odd_a() if partida.vencedor == 'A' else partida.odd_b()
        
        # Pega todas as apostas vencedoras
        apostas_vencedoras = partida.apostas.filter(time_escolhido=partida.vencedor)
        
        for aposta in apostas_vencedoras:
            premio = aposta.valor * odd_final
            # Adiciona o prêmio ao saldo do usuário
            perfil = aposta.usuario.perfil
            perfil.saldo += premio
            perfil.save()
            
            aposta.ganhou = True
            aposta.save()
        
        partida.finalizada = True
        partida.save()

class OpcaoInline(admin.TabularInline):
    model = Opcao
    extra = 2 # Mostra 2 campos vazios por padrão (Time A e Time B)

class ModalidadeAdmin(admin.ModelAdmin):
    inlines = [OpcaoInline]
    list_display = ['partida', 'nome', 'vencedora']

class ModalidadeInline(admin.StackedInline):
    model = Modalidade
    extra = 1

class PartidaAdmin(admin.ModelAdmin):
    inlines = [ModalidadeInline]
    list_display = ['nome', 'time_a', 'time_b', 'data_jogo']

    # Ação para pagar (Atualizada para a nova estrutura)
    @admin.action(description='Pagar Vencedores das Modalidades Selecionadas')
    def pagar_apostas(modeladmin, request, queryset):
        # Aqui o queryset são PARTIDAS
        for partida in queryset:
            for modalidade in partida.modalidades.all():
                opcao_vencedora = modalidade.vencedora
                if not opcao_vencedora:
                    continue # Pula se não tiver vencedor definido
                
                odd_final = opcao_vencedora.odd_atual()
                
                # Pega apostas vencedoras que ainda não foram pagas
                apostas = Aposta.objects.filter(opcao=opcao_vencedora, ganhou=False)
                
                for aposta in apostas:
                    premio = aposta.valor * odd_final
                    perfil = aposta.usuario.perfil
                    perfil.saldo += premio
                    perfil.save()
                    
                    aposta.ganhou = True
                    aposta.save()

    actions = [pagar_apostas]

admin.site.register(Partida, PartidaAdmin)
admin.site.register(Modalidade, ModalidadeAdmin) # Registre para editar opções depois se precisar
admin.site.register(Opcao)
admin.site.register(Aposta)
admin.site.register(Perfil)