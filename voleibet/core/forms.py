from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Partida, Modalidade, Opcao

# Formulário para seus amigos se cadastrarem
class RegistroForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'email'] # Pode pedir o que quiser

# Formulário para VOCÊ criar jogos (com calendário bonitinho)
class CriarJogoForm(forms.ModelForm):
    class Meta:
        model = Partida
        # Adicionei 'nome' no início da lista para ser o primeiro campo
        fields = ['nome', 'time_a', 'time_b', 'data_jogo'] 
        
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Jogo da Noite, Final...'}),
            'data_jogo': forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'time_a': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Time do João'}),
            'time_b': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Time do Pedro'}),
        }

class ModalidadeForm(forms.ModelForm):
    class Meta:
        model = Modalidade
        fields = ['nome']
        widgets = {
            'nome': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Vencedor, 1º Ponto, Total de Sets'})
        }

class OpcaoForm(forms.ModelForm):
    class Meta:
        model = Opcao
        fields = ['descricao']
        widgets = {
            'descricao': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ex: Time A, Menos de 20 pontos'})
        }