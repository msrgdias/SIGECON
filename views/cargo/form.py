import flet as ft
from services.cargo_service import atualizar_cargo

def abrir_form_edicao_cargo(page, conn, row, refresh):
    # Desempacotar com 9 campos se disponível
    if len(row) >= 8:
        id_curso, curso, vagas, cota, objetiva, pratica, titulos, nivel = row[:8]
        cursotce = row[8] if len(row) > 8 else ""
    else:
        id_curso, curso, vagas, cota, objetiva, pratica, titulos = row
        nivel = ""
        cursotce = ""
    
    campo_curso = ft.TextField(value=curso, label="Nome do Cargo", width=400)
    campo_vagas = ft.TextField(value=str(vagas) if vagas else "0", label="Número de Vagas", width=200)
    campo_cota = ft.TextField(value=str(cota) if cota else "0", label="Cota Inclusão", width=200)
    campo_cursotce = ft.TextField(value=cursotce if cursotce else "", label="CÓDIGO TCE", width=300)
    
    def salvar_click(e):
        resultado = atualizar_cargo(conn, id_curso, campo_curso.value, 
                                    int(campo_vagas.value) if campo_vagas.value else 0,
                                    int(campo_cota.value) if campo_cota.value else 0,
                                    objetiva, pratica, titulos, nivel, campo_cursotce.value)
        if resultado:
            popup.open = False
            page.update()
            refresh()
            print(f"Cargo {id_curso} atualizado para: {campo_curso.value}")
    
    def cancelar_click(e):
        popup.open = False
        page.update()
    
    popup = ft.AlertDialog(
        title=ft.Text(f"Editando Cargo #{id_curso}"),
        content=ft.Column([campo_curso, campo_vagas, campo_cota, campo_cursotce], spacing=20),
        actions=[
            ft.TextButton("Cancelar", on_click=cancelar_click),
            ft.FilledButton("Salvar", on_click=salvar_click),
        ],
    )
    
    page.dialog = popup
    popup.open = True
    page.update()