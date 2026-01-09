from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from .forms import RegistroForm, CriarJogoForm
from .models import Partida, Opcao, Aposta, Modalidade, Caixa
from django.contrib import messages
from decimal import Decimal
from .forms import CriarJogoForm, ModalidadeForm, OpcaoForm, Modalidade
from django.db import transaction

@login_required
def fazer_aposta(request, partida_id):
    # Nota: Agora o POST vem com o ID da OPÇÃO escolhida
    if request.method == 'POST':
        opcao_id = request.POST.get('opcao_id')
        valor = Decimal(request.POST.get('valor'))
        
        opcao = get_object_or_404(Opcao, id=opcao_id)
        modalidade = opcao.modalidade
        
        # 1. VERIFICAÇÃO DE APOSTA DUPLICADA NA MESMA MODALIDADE
        ja_apostou = Aposta.objects.filter(
            usuario=request.user, 
            opcao__modalidade=modalidade, 
            cancelada=False  # <--- O SEGREDO ESTÁ AQUI
        ).exists()
        
        if ja_apostou:
            messages.error(request, f"Você já tem uma aposta ativa em '{modalidade.nome}'.")
            return redirect('lista_jogos')

        # 2. VERIFICAÇÃO DE SALDO
        if request.user.perfil.saldo >= valor:
            request.user.perfil.saldo -= valor
            request.user.perfil.save()
            
            Aposta.objects.create(
                usuario=request.user,
                opcao=opcao,
                valor=valor
            )
            messages.success(request, "Aposta realizada com sucesso!")
        else:
            messages.error(request, "Saldo insuficiente!")
            
    return redirect('lista_jogos')

# A view lista_jogos permanece praticamente igual, pois passamos o objeto 'jogos'
# e o template vai varrer as modalidades
@login_required
def lista_jogos(request):
    jogos = Partida.objects.filter(finalizada=False).order_by('data_jogo')
    minhas_apostas = Aposta.objects.filter(usuario=request.user).order_by('-id')[:5]
    return render(request, 'index.html', {
        'jogos': jogos, 
        'saldo': request.user.perfil.saldo,
        'minhas_apostas': minhas_apostas
    })
# 1. Cadastro de Amigos
def registro(request):
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user) # Já loga o usuário direto
            return redirect('lista_jogos')
    else:
        form = RegistroForm()
    return render(request, 'registro.html', {'form': form})

# 2. Tela Principal (Dashboard)
@login_required
def lista_jogos(request):
    jogos = Partida.objects.filter(finalizada=False).order_by('data_jogo')
    minhas_apostas = Aposta.objects.filter(usuario=request.user).order_by('-id')[:5]
    return render(request, 'index.html', {
        'jogos': jogos, 
        'saldo': request.user.perfil.saldo,
        'minhas_apostas': minhas_apostas
    })

# 3. Área Exclusiva do Superuser (Criar Jogo)
# Esse decorador garante que só superusuários acessem
@user_passes_test(lambda u: u.is_superuser) 
@user_passes_test(lambda u: u.is_superuser) 
def criar_jogo(request):
    if request.method == 'POST':
        form = CriarJogoForm(request.POST)
        if form.is_valid():
            jogo = form.save()
            # MUDANÇA: Ao invés de ir para lista, vai para o gerenciador configurar as apostas
            return redirect('gerenciar_partida', partida_id=jogo.id)
    else:
        form = CriarJogoForm()
    return render(request, 'admin_criar_jogo.html', {'form': form})

# 2. NOVA VIEW: O Painel de Gestão
@user_passes_test(lambda u: u.is_superuser)
def gerenciar_partida(request, partida_id):
    partida = get_object_or_404(Partida, id=partida_id)
    # Passamos os formulários vazios para serem usados no template
    form_modalidade = ModalidadeForm()
    form_opcao = OpcaoForm()
    
    return render(request, 'admin_gerenciar_jogo.html', {
        'partida': partida,
        'form_modalidade': form_modalidade,
        'form_opcao': form_opcao
    })

# 3. VIEW: Adicionar Modalidade
@user_passes_test(lambda u: u.is_superuser)
def add_modalidade(request, partida_id):
    partida = get_object_or_404(Partida, id=partida_id)
    if request.method == 'POST':
        form = ModalidadeForm(request.POST)
        if form.is_valid():
            nova_mod = form.save(commit=False)
            nova_mod.partida = partida
            nova_mod.save()
            messages.success(request, "Modalidade adicionada!")
    return redirect('gerenciar_partida', partida_id=partida_id)

# 4. VIEW: Adicionar Opção
@user_passes_test(lambda u: u.is_superuser)
def add_opcao(request, modalidade_id):
    modalidade = get_object_or_404(Modalidade, id=modalidade_id)
    if request.method == 'POST':
        form = OpcaoForm(request.POST)
        if form.is_valid():
            nova_opt = form.save(commit=False)
            nova_opt.modalidade = modalidade
            nova_opt.save()
            messages.success(request, "Opção adicionada!")
            
            # Se for a primeira opção, define ela como vencedora provisória (opcional) ou lógica extra
            
    # Redireciona de volta para o jogo pai dessa modalidade
    return redirect('gerenciar_partida', partida_id=modalidade.partida.id)

@login_required
def cancelar_aposta(request, aposta_id):
    aposta = get_object_or_404(Aposta, id=aposta_id, usuario=request.user)
    
    if aposta.cancelada:
        messages.error(request, "Esta aposta já foi cancelada.")
        return redirect('lista_jogos')
        
    if aposta.opcao.modalidade.partida.finalizada:
        messages.error(request, "Não é possível cancelar apostas de jogos finalizados.")
        return redirect('lista_jogos')

    # Calcula quanto vai devolver
    reembolso = aposta.valor_reembolso
    lucro_casa = aposta.valor - reembolso
    # Executa o cancelamento
    aposta.cancelada = True
    aposta.save()
    
    # Devolve a grana pro perfil
    request.user.perfil.saldo += reembolso
    request.user.perfil.save()

    Caixa.depositar(lucro_casa)
    
    perda = aposta.valor - reembolso
    messages.warning(request, f"Aposta cancelada. Você recebeu {reembolso} de volta (Retenção da casa: {perda}).")
    
    return redirect('lista_jogos')
@user_passes_test(lambda u: u.is_superuser)
@transaction.atomic # Garante que ou paga todo mundo, ou não paga ninguém (evita erro no meio)
def encerrar_modalidade(request, modalidade_id):
    modalidade = get_object_or_404(Modalidade, id=modalidade_id)
    
    if request.method == 'POST':
        opcao_vencedora_id = request.POST.get('vencedora')
        opcao_vencedora = get_object_or_404(Opcao, id=opcao_vencedora_id)
        
        # 1. Verifica se já não foi paga antes para evitar duplicidade
        if modalidade.vencedora:
            messages.error(request, "Essa modalidade já foi encerrada e paga!")
            return redirect('gerenciar_partida', partida_id=modalidade.partida.id)
            
        # 2. Define a vencedora no banco
        modalidade.vencedora = opcao_vencedora
        modalidade.save()

        # 3. Cálculos Financeiros Finais
        pool_bruto = modalidade.total_apostado()
        lucro_casa = pool_bruto * Decimal('0.05') # 5% para nós
        
        # Deposita no Caixa
        Caixa.depositar(lucro_casa)
        
        # 4. Define a Odd Final Oficial (baseada no pool líquido)
        # Nota: Usamos a função que já criamos, ela já desconta os 5%
        odd_final = opcao_vencedora.odd_atual()
        
        # 5. Pagar os Vencedores
        apostas_vencedoras = Aposta.objects.filter(opcao=opcao_vencedora, cancelada=False)
        count_vencedores = 0
        
        for aposta in apostas_vencedoras:
            premio = aposta.valor * odd_final
            
            # Credita o usuário
            perfil = aposta.usuario.perfil
            perfil.saldo += premio
            perfil.save()
            
            # Marca a aposta como ganha
            aposta.ganhou = True
            aposta.save()
            count_vencedores += 1
            
        # 6. Atualizar as perdedoras (Opcional, só para controle)
        # As apostas nas outras opções continuam com ganhou=False, o que é correto.

        messages.success(request, f"Modalidade encerrada! Vencedor: {opcao_vencedora.descricao}. {count_vencedores} apostas pagas. Lucro da Casa: ${lucro_casa}")
        
    return redirect('gerenciar_partida', partida_id=modalidade.partida.id)