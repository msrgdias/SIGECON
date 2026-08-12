import flet as ft
from services.relatorio_capa_prova_service import gerar_pdf_capa_prova
import os
import tempfile
from datetime import datetime

def capa_prova_view(page, conn, set_content, titulo_concurso):
    
    # =========================================================
    # VARIÁVEIS DE ESTADO
    # =========================================================
    setor_selecionado = ft.Ref[ft.Dropdown]()
    status_text = ft.Text("", size=13)
    
    # =========================================================
    # APENAS 4 CAMPOS PARA O USUÁRIO INFORMAR
    # =========================================================
    
    # 1. NÚMERO DE QUESTÕES
    numero_questoes = ft.TextField(
        label="NÚMERO DE QUESTÕES",
        hint_text="Ex: 50",
        value="50",
        width=250,
        keyboard_type=ft.KeyboardType.NUMBER,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    # 2. TEMPO TOTAL DE PROVA (APENAS HORAS)
    tempo_total = ft.TextField(
        label="TEMPO TOTAL DE PROVA (horas)",
        hint_text="Ex: 3",
        value="3",
        width=250,
        keyboard_type=ft.KeyboardType.NUMBER,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    # 3. TEMPO PARA SAIR DA SALA (APENAS HORAS)
    tempo_saida = ft.TextField(
        label="TEMPO PARA SAIR DA SALA (horas)",
        hint_text="Ex: 2",
        value="2",
        width=250,
        keyboard_type=ft.KeyboardType.NUMBER,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    # 4. TEMPO PARA LEVAR O CADERNO (HORAS E MINUTOS)
    tempo_levar_horas = ft.TextField(
        label="TEMPO PARA LEVAR O CADERNO (horas)",
        hint_text="Ex: 2",
        value="2",
        width=180,
        keyboard_type=ft.KeyboardType.NUMBER,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    tempo_levar_minutos = ft.TextField(
        label="minutos",
        hint_text="Ex: 30 (ou 0 para ignorar)",
        value="30",
        width=170,
        keyboard_type=ft.KeyboardType.NUMBER,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    # =========================================================
    # FUNÇÃO PARA CONVERTER NÚMERO POR EXTENSO
    # =========================================================
    def numero_por_extenso(numero):
        """Converte números de 1 a 100 para extenso no feminino"""
        numeros = {
            1: "uma", 2: "duas", 3: "três", 4: "quatro", 5: "cinco",
            6: "seis", 7: "sete", 8: "oito", 9: "nove", 10: "dez",
            11: "onze", 12: "doze", 13: "treze", 14: "quatorze", 15: "quinze",
            16: "dezesseis", 17: "dezessete", 18: "dezoito", 19: "dezenove", 20: "vinte",
            21: "vinte e uma", 22: "vinte e duas", 23: "vinte e três", 24: "vinte e quatro", 25: "vinte e cinco",
            26: "vinte e seis", 27: "vinte e sete", 28: "vinte e oito", 29: "vinte e nove", 30: "trinta",
            31: "trinta e uma", 32: "trinta e duas", 33: "trinta e três", 34: "trinta e quatro", 35: "trinta e cinco",
            36: "trinta e seis", 37: "trinta e sete", 38: "trinta e oito", 39: "trinta e nove", 40: "quarenta",
            41: "quarenta e uma", 42: "quarenta e duas", 43: "quarenta e três", 44: "quarenta e quatro", 45: "quarenta e cinco",
            46: "quarenta e seis", 47: "quarenta e sete", 48: "quarenta e oito", 49: "quarenta e nove", 50: "cinquenta",
            51: "cinquenta e uma", 52: "cinquenta e duas", 53: "cinquenta e três", 54: "cinquenta e quatro", 55: "cinquenta e cinco",
            56: "cinquenta e seis", 57: "cinquenta e sete", 58: "cinquenta e oito", 59: "cinquenta e nove", 60: "sessenta",
        }
        return numeros.get(int(numero), str(numero))
    
    # =========================================================
    # FUNÇÃO PARA CARREGAR SETORES
    # =========================================================
    def carregar_setores():
        try:
            cursor = conn.cursor()
            id_concurso = titulo_concurso.split(' - ')[0] if ' - ' in titulo_concurso else None
            
            if id_concurso is None:
                cursor.execute("SELECT FIRST 1 ID_CONCURSO FROM CONCURSO")
                id_concurso = cursor.fetchone()[0]
            
            cursor.execute("""
                SELECT DISTINCT ID_SETOR, CODIGO, DESCRICAO 
                FROM CONCURSO_SETOR 
                WHERE ID_CONCURSO = ?
                ORDER BY CODIGO
            """, (id_concurso,))
            resultados = cursor.fetchall()
            setores = [{"id": row[0], "codigo": row[1], "descricao": row[2]} for row in resultados]
            return setores
        except Exception as e:
            print(f"Erro ao carregar setores: {e}")
            return []
    
    # =========================================================
    # FUNÇÕES DE OVERLAY
    # =========================================================
    def fechar_overlay(overlay):
        if overlay in page.overlay:
            page.overlay.remove(overlay)
            page.update()
    
    def mostrar_mensagem_erro(mensagem):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        confirm_card = ft.Container(
            width=400,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.WARNING, size=32, color=ft.Colors.ORANGE_400), ft.Text("ATENÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(mensagem, size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.FilledButton("OK", on_click=lambda ev: fechar_overlay(overlay_container), bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    # =========================================================
    # FUNÇÃO PARA CONFIRMAR E GERAR PDF
    # =========================================================
    def confirmar_geracao():
        data_relatorio = datetime.now().strftime("%d/%m/%Y")
        
        id_setor = None
        if setor_selecionado.current.value and setor_selecionado.current.value != "TODOS":
            id_setor = int(setor_selecionado.current.value)
        
        # Obter valores dos 4 campos
        num_questoes = int(numero_questoes.value) if numero_questoes.value else 50
        tempo_total_val = int(tempo_total.value) if tempo_total.value else 3
        tempo_saida_val = int(tempo_saida.value) if tempo_saida.value else 2
        tempo_levar_horas_val = int(tempo_levar_horas.value) if tempo_levar_horas.value else 2
        tempo_levar_minutos_val = int(tempo_levar_minutos.value) if tempo_levar_minutos.value else 0
        
        # Montar textos formatados
        texto_numero = numero_por_extenso(num_questoes)
        texto_tempo_total = f"{tempo_total_val} ({numero_por_extenso(tempo_total_val)}) hora(s)"
        texto_tempo_saida = f"{tempo_saida_val} ({numero_por_extenso(tempo_saida_val)}) hora(s)"
        
        if tempo_levar_minutos_val == 0:
            texto_levar_caderno = f"{tempo_levar_horas_val} ({numero_por_extenso(tempo_levar_horas_val)}) hora(s)"
        else:
            texto_levar_caderno = f"{tempo_levar_horas_val} ({numero_por_extenso(tempo_levar_horas_val)}) hora(s) e {tempo_levar_minutos_val} ({numero_por_extenso(tempo_levar_minutos_val)}) minutos"
        
        config = {
            'numero_questoes': num_questoes,
            'texto_numero_questoes': texto_numero,
            'tempo_total': texto_tempo_total,
            'tempo_saida': texto_tempo_saida,
            'tempo_levar_caderno': texto_levar_caderno
        }
        
        try:
            temp_dir = tempfile.gettempdir()
            nome_limpo = titulo_concurso.replace('/', '_').replace('\\', '_').replace(':', '_').replace('*', '_').replace('?', '_').replace('"', '_').replace('<', '_').replace('>', '_').replace('|', '_')
            
            if id_setor:
                cursor = conn.cursor()
                cursor.execute("SELECT CODIGO FROM CONCURSO_SETOR WHERE ID_SETOR = ?", (id_setor,))
                codigo_setor = cursor.fetchone()
                codigo_setor = codigo_setor[0] if codigo_setor else "setor"
                nome_arquivo = f"capas_prova_{nome_limpo[:40]}_{codigo_setor}.pdf"
            else:
                nome_arquivo = f"capas_prova_{nome_limpo[:50]}.pdf"
            
            caminho_pdf = os.path.join(temp_dir, nome_arquivo)
            
            sucesso = gerar_pdf_capa_prova(conn, titulo_concurso, caminho_pdf, data_relatorio, id_setor, config)
            
            if sucesso and os.path.exists(caminho_pdf):
                os.startfile(caminho_pdf)
            else:
                mostrar_mensagem_erro("Nenhum candidato alocado encontrado para o setor selecionado!")
            
        except Exception as ex:
            print(f"Erro: {str(ex)}")
            import traceback
            traceback.print_exc()
            mostrar_mensagem_erro(f"Erro ao gerar relatório: {str(ex)[:50]}")
    
    def mostrar_confirmacao_geracao(e):
        overlay_container = ft.Container(
            width=page.window.width,
            height=page.window.height,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            visible=True,
        )
        
        setor_info = "TODOS OS SETORES"
        if setor_selecionado.current.value and setor_selecionado.current.value != "TODOS":
            for setor in setores_disponiveis:
                if str(setor["id"]) == setor_selecionado.current.value:
                    setor_info = f"Setor {setor['codigo']} - {setor['descricao']}"
                    break
        
        num_questoes = int(numero_questoes.value) if numero_questoes.value else 50
        tempo_total_val = int(tempo_total.value) if tempo_total.value else 3
        tempo_saida_val = int(tempo_saida.value) if tempo_saida.value else 2
        tempo_levar_horas_val = int(tempo_levar_horas.value) if tempo_levar_horas.value else 2
        tempo_levar_minutos_val = int(tempo_levar_minutos.value) if tempo_levar_minutos.value else 0
        
        texto_levar = f"{tempo_levar_horas_val} hora(s)" if tempo_levar_minutos_val == 0 else f"{tempo_levar_horas_val} hora(s) e {tempo_levar_minutos_val} minuto(s)"
        
        confirm_card = ft.Container(
            width=550,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=25,
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=32, color=ft.Colors.BLUE_400), ft.Text("CONFIRMAR GERAÇÃO", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=10, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(f"Setor: {setor_info}", size=13, color=ft.Colors.WHITE),
                ft.Container(height=5),
                ft.Text(f"Questões: {num_questoes}", size=12, color=ft.Colors.GREY_400),
                ft.Text(f"Tempo Total: {tempo_total_val} hora(s)", size=12, color=ft.Colors.GREY_400),
                ft.Text(f"Sair da Sala: {tempo_saida_val} hora(s)", size=12, color=ft.Colors.GREY_400),
                ft.Text(f"Levar Caderno: {texto_levar}", size=12, color=ft.Colors.GREY_400),
                ft.Container(height=10),
                ft.Text("Deseja gerar as CAPAS DE PROVA?", size=13, color=ft.Colors.WHITE, text_align=ft.TextAlign.CENTER),
                ft.Text("Será gerada uma página por candidato.", size=11, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
                ft.Container(height=20),
                ft.Row([
                    ft.OutlinedButton("CANCELAR", on_click=lambda ev: fechar_overlay(overlay_container), expand=True),
                    ft.FilledButton("CONFIRMAR", on_click=lambda ev: [fechar_overlay(overlay_container), confirmar_geracao()], bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, expand=True),
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        
        overlay_container.content = ft.Column([ft.Container(expand=True), ft.Row([confirm_card], alignment=ft.MainAxisAlignment.CENTER), ft.Container(expand=True)], expand=True)
        page.overlay.append(overlay_container)
        page.update()
    
    def limpar_filtro(e):
        if setor_selecionado.current:
            setor_selecionado.current.value = "TODOS"
            page.update()
    
    # =========================================================
    # CARREGAR SETORES
    # =========================================================
    setores_disponiveis = carregar_setores()
    
    dropdown_options = [ft.dropdown.Option("TODOS", "TODOS OS SETORES")]
    for setor in setores_disponiveis:
        dropdown_options.append(ft.dropdown.Option(str(setor["id"]), f"{setor['codigo']} - {setor['descricao']}"))
    
    filtro_setor = ft.Dropdown(
        ref=setor_selecionado,
        label="FILTRAR POR SETOR",
        hint_text="Selecione um setor",
        options=dropdown_options,
        value="TODOS",
        width=400,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        focused_border_color=ft.Colors.BLUE_300,
        label_style=ft.TextStyle(color=ft.Colors.BLUE_400, weight=ft.FontWeight.W_500),
        text_style=ft.TextStyle(color=ft.Colors.WHITE, size=13),
        content_padding=ft.Padding(15, 15, 15, 15),
        border_radius=10,
    )
    
    btn_limpar = ft.IconButton(
        icon=ft.Icons.CLEAR,
        icon_color=ft.Colors.GREY_400,
        tooltip="Limpar filtro",
        on_click=limpar_filtro,
    )
    
    # =========================================================
    # COMPONENTES DA TELA
    # =========================================================
    titulo_tela = ft.Text("CAPA DE PROVA", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)
    
    config_prova_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.QUIZ, size=20, color=ft.Colors.ORANGE_400), ft.Text("CONFIGURAÇÃO DA PROVA", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([numero_questoes], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([tempo_total], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([tempo_saida], alignment=ft.MainAxisAlignment.CENTER),
                ft.Row([tempo_levar_horas, tempo_levar_minutos], alignment=ft.MainAxisAlignment.CENTER, spacing=10),
            ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=580,
        ),
    )
    
    filtros_container = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.FILTER_LIST, size=20, color=ft.Colors.BLUE_400), ft.Text("FILTROS", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Text("Setor:", size=13, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                    filtro_setor,
                    btn_limpar,
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=550,
        ),
    )
    
    info_card = ft.Card(
        elevation=2,
        content=ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.INFO, size=20, color=ft.Colors.BLUE_400), ft.Text("INFORMAÇÕES DO RELATÓRIO", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], spacing=8, alignment=ft.MainAxisAlignment.CENTER),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text(
                    "📋 Este relatório gera uma CAPA DE PROVA para cada candidato alocado,\n"
                    "contendo informações como nome, CPF, inscrição, cargo, setor, sala e carteira,\n"
                    "além das orientações e instruções para realização da prova.\n\n"
                    "💡 Dica: Utilize o filtro por setor para gerar capas apenas para um local específico.\n\n"
                    "📄 Será gerada uma página por candidato.",
                    size=12,
                    color=ft.Colors.GREY_400,
                    text_align=ft.TextAlign.CENTER,
                ),
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=20,
            bgcolor="#1E1E2E",
            border_radius=10,
            width=550,
        ),
    )
    
    btn_gerar = ft.FilledButton(
        "GERAR CAPAS PDF",
        icon=ft.Icons.DOWNLOAD,
        bgcolor=ft.Colors.RED_400,
        color=ft.Colors.WHITE,
        on_click=mostrar_confirmacao_geracao,
        width=280,
        height=45,
    )
    
    conteudo_principal = ft.Column(
        [
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.ARTICLE, size=40, color=ft.Colors.RED_400), titulo_tela], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=20),
            config_prova_card,
            ft.Container(height=20),
            filtros_container,
            ft.Container(height=20),
            info_card,
            ft.Container(height=30),
            btn_gerar,
            ft.Container(height=30),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )
    
    return ft.Container(
        content=conteudo_principal,
        expand=True,
        padding=20,
        bgcolor="#0A0E14",
    )