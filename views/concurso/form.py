# views/concurso/form.py
import flet as ft
from services.concurso_service import atualizar_concurso

def abrir_form_edicao(page, conn, row, refresh):
    id_c, descricao, grupo = row
    
    # Campos de edição
    campo_desc = ft.TextField(value=descricao, label="Descrição", width=400)
    campo_grupo = ft.TextField(value=grupo, label="Grupo", width=400)
    
    def salvar_click(e):
        # Atualizar o banco
        resultado = atualizar_concurso(conn, id_c, campo_desc.value, campo_grupo.value)
        
        if resultado:
            # Fechar o popup
            popup.open = False
            page.update()
            
            # Recarregar a lista
            refresh()
            
            # Mostrar sucesso
            print(f"Concurso {id_c} atualizado para: {campo_desc.value}")
    
    def cancelar_click(e):
        popup.open = False
        page.update()
    
    # Criar popup
    popup = ft.AlertDialog(
        title=ft.Text(f"Editando Concurso #{id_c}"),
        content=ft.Column([campo_desc, campo_grupo], spacing=20),
        actions=[
            ft.TextButton("Cancelar", on_click=cancelar_click),
            ft.FilledButton("Salvar", on_click=salvar_click),  # CORRIGIDO: ElevatedButton -> FilledButton
        ],
    )
    
    page.dialog = popup
    popup.open = True
    page.update()