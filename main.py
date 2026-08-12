# main.py
import flet as ft
import fdb
import os
from views.home import HomeView
from views.concurso.view import ConcursoView
from services.db import get_connection


def main(page: ft.Page):
    # Configuração da página
    page.title = "SIGECON - Sistema de Gerenciamento de Concursos"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.bgcolor = "#0A0E14"
    
    # Configurações da janela
    page.window.maximized = True
    page.window.width = 1280
    page.window.height = 720
    page.window.min_width = 1024
    page.window.min_height = 600
    
    # Conectar ao banco base
    conexao_base = None
    try:
        if not os.path.exists("Concursos"):
            os.makedirs("Concursos")
        
        conexao_base = get_connection()
        print("Conectado ao banco base com sucesso!")
    except Exception as e:
        print(f"Erro ao conectar ao banco base: {e}")
        conexao_base = None
    
    # Estado atual
    current_concurso = None
    current_container = None
    
    # Função para atualizar o conteúdo da página (NÃO remove o menu)
    def set_content(content):
        """Atualiza o conteúdo principal da página - mantém o menu"""
        nonlocal current_container
        
        # Se o conteúdo atual é um Row (com sidebar e conteúdo), precisamos substituir apenas o conteúdo
        if current_container and hasattr(current_container, 'controls') and len(current_container.controls) == 2:
            # Mantém a sidebar, substitui apenas o container de conteúdo
            sidebar = current_container.controls[0]
            new_content_container = ft.Container(
                content=content,
                expand=True,
                padding=20,
                bgcolor="#0A0E14",
            )
            new_container = ft.Row([sidebar, new_content_container], spacing=0, expand=True)
            page.controls.clear()
            page.add(new_container)
            current_container = new_container
        else:
            # Primeira vez ou caso especial
            page.controls.clear()
            page.add(content)
            current_container = content
        
        page.update()
    
    def abrir_concurso(caminho, titulo):
        nonlocal current_concurso, current_container
        
        current_concurso = {"caminho": caminho, "titulo": titulo}
        
        if not os.path.exists(caminho):
            print(f"Arquivo do concurso não encontrado: {caminho}")
            page.snack_bar = ft.SnackBar(
                ft.Text(f"❌ Arquivo do concurso não encontrado: {caminho}"), 
                bgcolor=ft.Colors.RED_400
            )
            page.snack_bar.open = True
            voltar_home()
            return
        
        try:
            conn_concurso = fdb.connect(
                host='localhost',
                database=caminho,
                user='sysdba',
                password='masterkey',
                charset='WIN1252'
            )
            print(f"Conectado ao concurso: {titulo}")
        except Exception as e:
            print(f"Erro ao conectar ao concurso: {e}")
            conn_concurso = None
            page.snack_bar = ft.SnackBar(
                ft.Text(f"❌ Erro ao conectar ao concurso: {str(e)[:50]}"), 
                bgcolor=ft.Colors.RED_400
            )
            page.snack_bar.open = True
            voltar_home()
            return
        
        # Criar a view do concurso com a função set_content
        concurso_view = ConcursoView(page, conn_concurso, set_content, voltar_home)
        current_container = concurso_view.build()
        
        page.controls.clear()
        page.add(current_container)
        page.update()

    def voltar_home():
        nonlocal current_concurso, current_container
        current_concurso = None
        current_container = None
        page.controls.clear()
        home = HomeView(page, abrir_concurso, conexao_base)
        page.add(home)
        page.update()

    # Iniciar com HomeView
    home = HomeView(page, abrir_concurso, conexao_base)
    page.add(home)
    page.update()


if __name__ == "__main__":
    ft.app(target=main)