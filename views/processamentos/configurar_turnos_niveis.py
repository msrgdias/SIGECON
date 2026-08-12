import flet as ft
from services.local_prova_service import (
    listar_niveis_disponiveis,
    obter_configuracao_niveis_turnos,
    salvar_configuracao_niveis_turnos,
    validar_capacidade_por_turno,
    get_capacidade_por_turno
)

def configurar_turnos_niveis_view(page, conn, set_content, id_concurso, voltar_callback):
    
    status_text = ft.Text("", size=13)
    
    niveis = listar_niveis_disponiveis(conn, id_concurso)
    config_atual = obter_configuracao_niveis_turnos(conn, id_concurso)
    capacidade_turno = get_capacidade_por_turno(conn, id_concurso)
    
    turno_nomes = {0: "MANHÃ", 1: "TARDE", 2: "NOITE"}
    turno_cores = {0: ft.Colors.ORANGE_400, 1: ft.Colors.BLUE_400, 2: ft.Colors.PURPLE_400}
    
    config_controls = {}
    cards_niveis = []
    
    for nivel in niveis:
        turno_atual = config_atual.get(nivel, 0)
        
        dropdown_turno = ft.Dropdown(
            label=f"Turno",
            value=str(turno_atual),
            options=[
                ft.dropdown.Option("0", "MANHÃ"),
                ft.dropdown.Option("1", "TARDE"),
                ft.dropdown.Option("2", "NOITE"),
            ],
            width=150,
            bgcolor="#2A2A3E",
            color=ft.Colors.WHITE,
            border_color=ft.Colors.BLUE_400,
        )
        
        config_controls[nivel] = dropdown_turno
        
        card = ft.Card(
            elevation=2,
            content=ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.SCHOOL, size=20, color=ft.Colors.BLUE_400),
                    ft.Text(nivel, size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE, width=200),
                    dropdown_turno,
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                padding=15,
                bgcolor="#1E1E2E",
                border_radius=10,
            ),
        )
        cards_niveis.append(card)
    
    resumo_text = ft.Text("", size=13, selectable=True)
    
    def atualizar_resumo():
        config_teste = {}
        for nivel, dropdown in config_controls.items():
            config_teste[nivel] = int(dropdown.value)
        
        validacao = validar_capacidade_por_turno(conn, id_concurso, config_teste)
        
        resumo_text.value = ""
        for turno in [0, 1, 2]:
            candidatos = validacao['candidatos_por_turno'].get(turno, 0)
            capacidade = validacao['capacidade_por_turno'].get(turno, 0)
            cor = ft.Colors.GREEN_400 if candidatos <= capacidade else ft.Colors.RED_400
            resumo_text.value += f"\n{turno_nomes[turno]}: {candidatos} candidatos / {capacidade} vagas"
        
        if validacao['valido']:
            resumo_text.color = ft.Colors.GREEN_400
            resumo_text.value = "✅ VAGAS SUFICIENTES!" + resumo_text.value
        else:
            resumo_text.color = ft.Colors.RED_400
            resumo_text.value = "❌ PROBLEMAS NA DISTRIBUIÇÃO:\n" + "\n".join(validacao['mensagens'])
        
        if validacao['niveis_sem_config']:
            resumo_text.value += f"\n\n⚠️ Níveis sem configuração: {', '.join(validacao['niveis_sem_config'])}"
            resumo_text.color = ft.Colors.ORANGE_400
        
        page.update()
    
    def salvar_configuracao(e):
        nova_config = {}
        for nivel, dropdown in config_controls.items():
            nova_config[nivel] = int(dropdown.value)
        
        validacao = validar_capacidade_por_turno(conn, id_concurso, nova_config)
        
        if not validacao['valido']:
            status_text.value = "❌ " + "; ".join(validacao['mensagens'])
            status_text.color = ft.Colors.RED_400
            page.update()
            return
        
        sucesso = salvar_configuracao_niveis_turnos(conn, id_concurso, nova_config)
        
        if sucesso:
            status_text.value = "✓ Configuração salva com sucesso!"
            status_text.color = ft.Colors.GREEN_400
            page.update()
            voltar_callback()
        else:
            status_text.value = "❌ Erro ao salvar configuração!"
            status_text.color = ft.Colors.RED_400
            page.update()
    
    def cancelar(e):
        voltar_callback()
    
    btn_recalcular = ft.FilledButton(
        "VERIFICAR DISTRIBUIÇÃO",
        icon=ft.Icons.CALCULATE,
        on_click=lambda e: atualizar_resumo(),
        bgcolor=ft.Colors.BLUE_400,
    )
    
    atualizar_resumo()
    
    return ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.SETTINGS, size=40, color=ft.Colors.BLUE_400),
                ft.Text("CONFIGURAR TURNOS POR NÍVEL", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
            ], spacing=10),
            ft.Container(height=10),
            ft.Text("Defina em qual turno cada nível será alocado:", size=14, color=ft.Colors.GREY_400),
            ft.Container(height=20),
            ft.Column(cards_niveis, spacing=10, scroll=ft.ScrollMode.AUTO, height=400),
            ft.Divider(),
            ft.Card(
                content=ft.Container(
                    content=ft.Column([
                        ft.Text("RESUMO DA DISTRIBUIÇÃO", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                        resumo_text,
                        ft.Row([btn_recalcular], alignment=ft.MainAxisAlignment.CENTER),
                    ], spacing=10),
                    padding=20,
                    bgcolor="#1E1E2E",
                ),
            ),
            status_text,
            ft.Divider(),
            ft.Row([
                ft.TextButton("CANCELAR", on_click=cancelar),
                ft.FilledButton("SALVAR CONFIGURAÇÃO", on_click=salvar_configuracao, bgcolor=ft.Colors.GREEN_400),
            ], alignment=ft.MainAxisAlignment.END, spacing=10),
        ], spacing=15, scroll=ft.ScrollMode.AUTO, expand=True),
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )