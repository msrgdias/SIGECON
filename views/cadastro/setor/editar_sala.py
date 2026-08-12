import flet as ft
from services.setor_service import (
    adicionar_sala,
    atualizar_sala,
    obter_sala_por_id,
    listar_salas_por_setor,
    excluir_sala,
    listar_tipos_atendimento_para_reserva
)

def editar_sala_view(page, conn, sala_id, id_setor, voltar_callback, id_concurso):
    """Tela de edição de sala recebendo apenas o ID da sala"""
    
    # Buscar a sala completa do banco
    sala = obter_sala_por_id(conn, sala_id)
    
    # Buscar tipos de atendimento
    tipos_atendimento = listar_tipos_atendimento_para_reserva(conn, id_concurso)
    opcoes_tipos = [ft.dropdown.Option("", "SELECIONE...")] + \
                   [ft.dropdown.Option(str(t[1]), t[1]) for t in tipos_atendimento]
    
    if not sala:
        voltar_callback()
        return
    
    # Desempacotar os valores
    (id_sala, _, sequencial, descricao, referencia, localizacao, 
     quant_carteira, reservar, tipo_reserva) = sala
    
    status_text = ft.Text("", size=13)
    
    # Campos do formulário
    campo_sequencial = ft.TextField(
        value=str(sequencial) if sequencial else "0", 
        label="SEQUENCIAL", 
        width=150, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE, 
        keyboard_type=ft.KeyboardType.NUMBER
    )
    campo_descricao = ft.TextField(
        value=descricao or "", 
        label="DESCRIÇÃO", 
        width=400, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE
    )
    campo_referencia = ft.TextField(
        value=referencia or "", 
        label="REFERÊNCIA", 
        width=150, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE
    )
    campo_localizacao = ft.TextField(
        value=localizacao or "", 
        label="LOCALIZAÇÃO", 
        width=300, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE
    )
    campo_quant_carteira = ft.TextField(
        value=str(quant_carteira) if quant_carteira else "0", 
        label="QUANTIDADE DE CARTEIRAS", 
        width=200, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE, 
        keyboard_type=ft.KeyboardType.NUMBER
    )
    
    dropdown_reservar = ft.Dropdown(
        label="RESERVAR",
        value=reservar if reservar else "NÃO",
        options=[
            ft.dropdown.Option("SIM", "SIM"),
            ft.dropdown.Option("NÃO", "NÃO"),
        ],
        width=150,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
    )
    
    # Dropdown para TIPO DE RESERVA (agora com opções da tabela)
    dropdown_tipo_reserva = ft.Dropdown(
        label="TIPO DE RESERVA",
        value=tipo_reserva if tipo_reserva else "",
        options=opcoes_tipos,
        width=300,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
    )
    
    def salvar_edicao(e):
        try:
            sequencial_val = int(campo_sequencial.value) if campo_sequencial.value else 0
            quant_carteira_val = int(campo_quant_carteira.value) if campo_quant_carteira.value else 0
        except ValueError:
            status_text.value = "❌ VALORES NUMÉRICOS INVÁLIDOS!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        sucesso = atualizar_sala(
            conn, id_sala, sequencial_val, campo_descricao.value, campo_referencia.value,
            campo_localizacao.value, quant_carteira_val, dropdown_reservar.value, 
            dropdown_tipo_reserva.value if dropdown_tipo_reserva.value else None
        )
        
        if sucesso:
            status_text.value = "✓ SALA ATUALIZADA COM SUCESSO!"
            status_text.color = ft.Colors.GREEN_400
            page.update()
            voltar_callback()
        else:
            status_text.value = "❌ ERRO AO ATUALIZAR SALA!"
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def cancelar_edicao(e):
        print("Cancelando edição da sala")
        voltar_callback()
    
    btn_cancelar = ft.TextButton("CANCELAR", on_click=cancelar_edicao)
    btn_salvar = ft.FilledButton("SALVAR", on_click=salvar_edicao, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE)
    
    return ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.MEETING_ROOM, size=40, color=ft.Colors.BLUE_400), 
                ft.Text("EDITAR SALA", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
            ], spacing=10),
            ft.Card(
                content=ft.Container(
                    content=ft.Column([
                        ft.Text("DADOS DA SALA", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                        ft.Divider(),
                        ft.Row([campo_sequencial, campo_descricao], spacing=10, wrap=True),
                        ft.Row([campo_referencia, campo_localizacao], spacing=10, wrap=True),
                        ft.Row([campo_quant_carteira, dropdown_reservar], spacing=10, wrap=True),
                        dropdown_tipo_reserva,
                        status_text,
                        ft.Divider(),
                        ft.Row([btn_cancelar, btn_salvar], alignment=ft.MainAxisAlignment.END, spacing=10),
                    ], spacing=15),
                    padding=30,
                    bgcolor="#1E1E2E",
                    border_radius=15,
                ),
                elevation=5,
            ),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )


def nova_sala_view(page, conn, voltar_callback, id_setor, id_concurso):
    status_text = ft.Text("", size=13)
    
    # Buscar tipos de atendimento
    tipos_atendimento = listar_tipos_atendimento_para_reserva(conn, id_concurso)
    opcoes_tipos = [ft.dropdown.Option("", "SELECIONE...")] + \
                   [ft.dropdown.Option(str(t[1]), t[1]) for t in tipos_atendimento]
    
    # Campos do formulário - todas as variáveis definidas localmente
    campo_sequencial = ft.TextField(
        label="SEQUENCIAL", 
        width=150, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE, 
        keyboard_type=ft.KeyboardType.NUMBER, 
        value="0"
    )
    campo_descricao = ft.TextField(
        label="DESCRIÇÃO", 
        width=400, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE
    )
    campo_referencia = ft.TextField(
        label="REFERÊNCIA", 
        width=150, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE
    )
    campo_localizacao = ft.TextField(
        label="LOCALIZAÇÃO", 
        width=300, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE
    )
    campo_quant_carteira = ft.TextField(
        label="QUANTIDADE DE CARTEIRAS", 
        width=200, 
        bgcolor="#2A2A3E", 
        color=ft.Colors.WHITE, 
        keyboard_type=ft.KeyboardType.NUMBER, 
        value="0"
    )
    
    dropdown_reservar = ft.Dropdown(
        label="RESERVAR",
        value="NÃO",
        options=[
            ft.dropdown.Option("SIM", "SIM"),
            ft.dropdown.Option("NÃO", "NÃO"),
        ],
        width=120,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
    )
    
    # Dropdown para TIPO DE RESERVA
    dropdown_tipo_reserva = ft.Dropdown(
        label="TIPO DE RESERVA",
        value="",
        options=opcoes_tipos,
        width=300,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
    )
    
    def salvar_nova(e):
        if not campo_descricao.value:
            status_text.value = "❌ A DESCRIÇÃO É OBRIGATÓRIA!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        try:
            sequencial_val = int(campo_sequencial.value) if campo_sequencial.value else 0
            quant_carteira_val = int(campo_quant_carteira.value) if campo_quant_carteira.value else 0
        except ValueError:
            status_text.value = "❌ VALORES NUMÉRICOS INVÁLIDOS!"
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        sucesso = adicionar_sala(
            conn, id_concurso, id_setor, sequencial_val, campo_descricao.value, campo_referencia.value,
            campo_localizacao.value, quant_carteira_val, dropdown_reservar.value, 
            dropdown_tipo_reserva.value if dropdown_tipo_reserva.value else None
        )
        
        if sucesso:
            status_text.value = "✓ SALA ADICIONADA COM SUCESSO!"
            status_text.color = ft.Colors.GREEN_400
            page.update()
            voltar_callback()
        else:
            status_text.value = "❌ ERRO AO ADICIONAR SALA!"
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def cancelar_nova(e):
        print("Cancelando criação de sala")
        voltar_callback()
    
    btn_cancelar = ft.TextButton("CANCELAR", on_click=cancelar_nova)
    btn_salvar = ft.FilledButton("SALVAR", on_click=salvar_nova, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE)
    
    return ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.ADD, size=40, color=ft.Colors.BLUE_400), 
                ft.Text("NOVA SALA", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
            ], spacing=10),
            ft.Card(
                content=ft.Container(
                    content=ft.Column([
                        ft.Text("DADOS DA SALA", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                        ft.Divider(),
                        ft.Row([campo_sequencial, campo_descricao], spacing=10, wrap=True),
                        ft.Row([campo_referencia, campo_localizacao], spacing=10, wrap=True),
                        ft.Row([campo_quant_carteira, dropdown_reservar], spacing=10, wrap=True),
                        dropdown_tipo_reserva,
                        status_text,
                        ft.Divider(),
                        ft.Row([btn_cancelar, btn_salvar], alignment=ft.MainAxisAlignment.END, spacing=10),
                    ], spacing=15),
                    padding=30,
                    bgcolor="#1E1E2E",
                    border_radius=15,
                ),
                elevation=5,
            ),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )