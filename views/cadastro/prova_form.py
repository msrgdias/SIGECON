import flet as ft
from services.prova_service import (
    salvar_prova,
    buscar_prova
)

def prova_form_view(page, conn, set_content, titulo_concurso, id_concurso, id_prova=None):
    """Tela de formulário para adicionar/editar prova"""
    
    from views.cadastro.prova import provas_view
    
    # Se tem id_prova, estamos editando
    modo_edicao = id_prova is not None
    
    # Buscar dados se for edição
    dados = {}
    if modo_edicao:
        prova = buscar_prova(conn, id_prova)
        if prova:
            dados = {
                'prova': prova[1],
                'tipo': prova[2],
                'peso': str(prova[3]),
                'questao': prova[4],
                'inicial': prova[5],
                'final': prova[6],
                'nivel': prova[7],
            }
    
    # Buscar níveis disponíveis
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT NIVEL
        FROM CONCURSO_PROVA
        WHERE ID_CONCURSO = ? AND NIVEL IS NOT NULL
        UNION
        SELECT DISTINCT NIVEL
        FROM CURSOS
        WHERE ID_CONCURSO = ? AND NIVEL IS NOT NULL
    """, (id_concurso, id_concurso))
    niveis = cursor.fetchall()
    
    def converter_maiusculo(e):
        """Converte o texto para maiúsculo"""
        e.control.value = e.control.value.upper()
        page.update()
    
    # Criar campos
    campo_nome = ft.TextField(
        label="NOME DA PROVA",
        value=dados.get('prova', ''),
        width=450,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        on_change=converter_maiusculo,  # Converte para maiúsculo enquanto digita
    )
    
    campo_tipo = ft.Dropdown(
        label="TIPO",
        options=[
            ft.dropdown.Option("OBJETIVA", "OBJETIVA"),
            ft.dropdown.Option("DISCURSIVA", "DISCURSIVA")
        ],
        value=dados.get('tipo', 'OBJETIVA'),
        width=450,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
    )
    
    campo_peso = ft.TextField(
        label="PESO",
        value=dados.get('peso', ''),
        width=450,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        input_filter=ft.NumbersOnlyInputFilter(),  # Apenas números
    )
    
    campo_inicial = ft.TextField(
        label="QUESTÃO INICIAL",
        value=dados.get('inicial', ''),
        width=140,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        text_align=ft.TextAlign.CENTER,
        input_filter=ft.NumbersOnlyInputFilter(),  # Apenas números
    )
    
    campo_final = ft.TextField(
        label="QUESTÃO FINAL",
        value=dados.get('final', ''),
        width=140,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        text_align=ft.TextAlign.CENTER,
        input_filter=ft.NumbersOnlyInputFilter(),  # Apenas números
    )
    
    campo_total = ft.TextField(
        label="TOTAL",
        value=dados.get('questao', ''),
        width=140,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
        text_align=ft.TextAlign.CENTER,
        read_only=True,
    )
    
    def calcular_total(e):
        try:
            ini = int(campo_inicial.value) if campo_inicial.value else 0
            fim = int(campo_final.value) if campo_final.value else 0
            if ini > 0 and fim > 0 and fim >= ini:
                campo_total.value = str(fim - ini + 1)
                campo_total.color = ft.Colors.GREEN_400
            else:
                campo_total.value = ""
                campo_total.color = ft.Colors.RED_400
            page.update()
        except:
            campo_total.value = ""
            page.update()
    
    campo_inicial.on_change = calcular_total
    campo_final.on_change = calcular_total
    
    opcoes_nivel = [ft.dropdown.Option(str(n[0]), str(n[0])) for n in niveis if n[0]]
    campo_nivel = ft.Dropdown(
        label="NÍVEL",
        options=opcoes_nivel,
        value=dados.get('nivel', ''),
        width=450,
        bgcolor="#2A2A3E",
        color=ft.Colors.WHITE,
        border_color=ft.Colors.BLUE_400,
    )
    
    def mostrar_erro(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"❌ {mensagem}"), bgcolor=ft.Colors.RED_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def mostrar_sucesso(mensagem):
        page.snack_bar = ft.SnackBar(ft.Text(f"✓ {mensagem}"), bgcolor=ft.Colors.GREEN_700, duration=3000)
        page.snack_bar.open = True
        page.update()
    
    def voltar_para_lista():
        """Volta para a tela de listagem de provas"""
        set_content(provas_view(page, conn, set_content, titulo_concurso))
    
    def salvar(e):
        # Validar campos
        if not campo_nome.value:
            mostrar_erro("Informe o nome da prova")
            return
        if not campo_nivel.value:
            mostrar_erro("Selecione o nível")
            return
        if not campo_inicial.value or not campo_final.value:
            mostrar_erro("Informe as questões inicial e final")
            return
        
        try:
            ini = int(campo_inicial.value)
            fim = int(campo_final.value)
            total = fim - ini + 1
        except:
            mostrar_erro("Questões inválidas")
            return
        
        dados_salvar = {
            'prova': campo_nome.value.upper(),  # Garantir maiúsculo
            'tipo': campo_tipo.value,
            'peso': float(campo_peso.value) if campo_peso.value else 0,
            'inicial': campo_inicial.value,
            'final': campo_final.value,
            'questao': str(total),
            'nivel': campo_nivel.value,
        }
        
        if modo_edicao:
            dados_salvar['id_prova'] = id_prova
        
        if salvar_prova(conn, id_concurso, dados_salvar):
            mostrar_sucesso("Prova salva com sucesso!")
            voltar_para_lista()
        else:
            mostrar_erro("Erro ao salvar prova")
    
    def voltar(e):
        voltar_para_lista()
    
    titulo = "EDITAR PROVA" if modo_edicao else "NOVA PROVA"
    
    return ft.Container(
        content=ft.Column([
            ft.Container(height=20),
            ft.Row([ft.Icon(ft.Icons.QUIZ, size=40, color=ft.Colors.BLUE_400), ft.Text(titulo, size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE)], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=10),
            ft.Text(f"Concurso: {titulo_concurso}", size=14, color=ft.Colors.GREY_400, text_align=ft.TextAlign.CENTER),
            ft.Container(height=30),
            
            ft.Container(
                content=ft.Column([
                    campo_nome,
                    campo_tipo,
                    campo_peso,
                    ft.Row([campo_inicial, campo_final, campo_total], alignment=ft.MainAxisAlignment.CENTER),
                    campo_nivel,
                    ft.Container(height=30),
                    ft.Row([
                        ft.ElevatedButton("SALVAR", icon=ft.Icons.SAVE, bgcolor=ft.Colors.BLUE_400, color=ft.Colors.WHITE, on_click=salvar, width=150),
                        ft.ElevatedButton("CANCELAR", icon=ft.Icons.CANCEL, bgcolor=ft.Colors.GREY_700, color=ft.Colors.WHITE, on_click=voltar, width=150),
                    ], alignment=ft.MainAxisAlignment.CENTER, spacing=20),
                ], spacing=15, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                padding=20,
                bgcolor="#1E1E2E",
                border_radius=10,
                width=550,
            ),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        expand=True,
    )