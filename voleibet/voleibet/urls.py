from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Autenticação
    path('registro/', views.registro, name='registro'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),

    # App
    path('', views.lista_jogos, name='lista_jogos'),
    path('apostar/<int:partida_id>/', views.fazer_aposta, name='fazer_aposta'),
    
    # Area Admin Customizada
    path('gerenciar/novo-jogo/', views.criar_jogo, name='criar_jogo'),
    path('gerenciar/jogo/<int:partida_id>/', views.gerenciar_partida, name='gerenciar_partida'),
    
    # Rotas funcionais (processam o formulário e voltam pro painel)
    path('gerenciar/add-modalidade/<int:partida_id>/', views.add_modalidade, name='add_modalidade'),
    path('gerenciar/add-opcao/<int:modalidade_id>/', views.add_opcao, name='add_opcao'),
    path('cancelar/<int:aposta_id>/', views.cancelar_aposta, name='cancelar_aposta'),
    path('gerenciar/encerrar-modalidade/<int:modalidade_id>/', views.encerrar_modalidade, name='encerrar_modalidade'),
]