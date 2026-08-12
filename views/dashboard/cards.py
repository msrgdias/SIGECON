# views/dashboard/cards.py
import flet as ft
from datetime import datetime

def create_stat_card(title, value, icon, color, subtitle=""):
    """Cria um card de estatística com design moderno"""
    return ft.Container(
        width=240,
        height=130,
        bgcolor="#1E1E2E",
        border_radius=15,
        padding=15,
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Icon(icon, size=28, color=color),
                            bgcolor=ft.Colors.with_opacity(0.1, color),
                            border_radius=10,
                            padding=8,
                        ),
                        ft.Text(title, size=13, color=ft.Colors.GREY_400, weight=ft.FontWeight.W_500),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=5),
                ft.Text(str(value), size=34, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Text(subtitle, size=10, color=ft.Colors.GREY_500) if subtitle else ft.Container(),
            ],
            spacing=5,
        ),
    )


def create_gender_card(candidatos_por_sexo, expanded=False):
    """Cria um card de distribuição por sexo com design moderno e circular"""
    
    total = candidatos_por_sexo.get('M', 0) + candidatos_por_sexo.get('F', 0)
    
    if total == 0:
        total = 1
        percent_m = 0
        percent_f = 0
    else:
        percent_m = (candidatos_por_sexo.get('M', 0) / total * 100)
        percent_f = (candidatos_por_sexo.get('F', 0) / total * 100)
    
    width = 400 if expanded else 280
    
    return ft.Container(
        width=width,
        bgcolor="#1E1E2E",
        border_radius=20,
        padding=20,
        content=ft.Column([
            ft.Row([
                ft.Container(
                    content=ft.Icon(ft.Icons.PEOPLE_ALT, size=24, color=ft.Colors.WHITE),
                    bgcolor=ft.Colors.PURPLE_400,
                    border_radius=12,
                    padding=8,
                ),
                ft.Text("Distribuição por Gênero", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Container(expand=True),
                ft.Container(
                    content=ft.Text(f"Total: {total}", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                    bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.BLUE_400),
                    border_radius=15,
                    padding=ft.Padding(12, 4, 12, 4),
                ),
            ]),
            ft.Divider(color=ft.Colors.GREY_800, thickness=1),
            ft.Container(height=10),
            ft.Text("Distribuição Percentual", size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_300),
            ft.Container(height=10),
            ft.Row([
                ft.Container(
                    expand=True,
                    bgcolor="#2A2A3E",
                    border_radius=15,
                    padding=15,
                    content=ft.Column([
                        ft.Row([
                            ft.Icon(ft.Icons.MALE, size=24, color=ft.Colors.BLUE_400),
                            ft.Text("Masculino", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                        ], spacing=8),
                        ft.Text(str(candidatos_por_sexo.get('M', 0)), size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ft.Text(f"{percent_m:.1f}%", size=16, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                        ft.ProgressBar(
                            value=percent_m/100,
                            color=ft.Colors.BLUE_400,
                            bgcolor=ft.Colors.GREY_800,
                            height=8,
                            border_radius=4,
                        ),
                    ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ),
                ft.Container(width=15),
                ft.Container(
                    expand=True,
                    bgcolor="#2A2A3E",
                    border_radius=15,
                    padding=15,
                    content=ft.Column([
                        ft.Row([
                            ft.Icon(ft.Icons.FEMALE, size=24, color=ft.Colors.PINK_400),
                            ft.Text("Feminino", size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.PINK_400),
                        ], spacing=8),
                        ft.Text(str(candidatos_por_sexo.get('F', 0)), size=28, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ft.Text(f"{percent_f:.1f}%", size=16, color=ft.Colors.PINK_400, weight=ft.FontWeight.BOLD),
                        ft.ProgressBar(
                            value=percent_f/100,
                            color=ft.Colors.PINK_400,
                            bgcolor=ft.Colors.GREY_800,
                            height=8,
                            border_radius=4,
                        ),
                    ], spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ),
            ], spacing=0),
            ft.Container(height=10),
            ft.Row([
                ft.Container(expand=True),
                ft.Icon(ft.Icons.WC, size=16, color=ft.Colors.GREY_600),
                ft.Text("Dados atualizados", size=9, color=ft.Colors.GREY_600),
            ], spacing=4),
        ], spacing=12),
    )


def create_nivel_card(inscritos_por_nivel):
    """Cria um card de inscritos por nível com cores distintas"""
    
    total = sum(nivel['total'] for nivel in inscritos_por_nivel)
    
    if total == 0:
        total = 1
    
    cores = {
        'FUNDAMENTAL': ft.Colors.RED_400,
        'MEDIO': ft.Colors.BLUE_400,
        'SUPERIOR': ft.Colors.GREEN_400,
        'SUPERIOR MAGISTERIO': ft.Colors.PURPLE_400,
        'TECNICO': ft.Colors.CYAN_400,
    }
    
    cores_alternativas = [
        ft.Colors.AMBER_400, ft.Colors.TEAL_400, ft.Colors.INDIGO_400,
        ft.Colors.PINK_400, ft.Colors.LIME_400,
    ]
    
    def get_cor_nivel(nivel, index):
        nivel_upper = nivel.upper()
        for key, color in cores.items():
            if key.upper() == nivel_upper:
                return color
        return cores_alternativas[index % len(cores_alternativas)]
    
    return ft.Container(
        width=280,
        bgcolor="#1E1E2E",
        border_radius=15,
        padding=20,
        content=ft.Column([
            ft.Row([
                ft.Container(
                    content=ft.Icon(ft.Icons.SCHOOL, size=24, color=ft.Colors.GREEN_400),
                    bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.GREEN_400),
                    border_radius=10,
                    padding=8,
                ),
                ft.Text("Por Nível", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Container(expand=True),
                ft.Container(
                    content=ft.Text(f"Total: {total}", size=10, color=ft.Colors.GREY_500),
                ),
            ]),
            ft.Divider(color=ft.Colors.GREY_800),
            ft.Column([
                ft.Container(
                    content=ft.Row([
                        ft.Container(
                            width=10,
                            height=10,
                            bgcolor=get_cor_nivel(nivel['nivel'], idx),
                            border_radius=5,
                        ),
                        ft.Text(nivel['nivel'], size=12, color=ft.Colors.GREY_300, expand=True),
                        ft.Text(str(nivel['total']), size=14, weight=ft.FontWeight.BOLD, 
                               color=get_cor_nivel(nivel['nivel'], idx)),
                        ft.Text(f"({((nivel['total'] / total) * 100):.0f}%)", size=10, color=ft.Colors.GREY_500),
                    ], spacing=8, alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    padding=ft.Padding(0, 4, 0, 4),
                ) for idx, nivel in enumerate(inscritos_por_nivel[:6])
            ], spacing=5),
        ], spacing=10),
    )


def create_top_cargos_card(cargos):
    """Cria o card de cargos com design moderno"""
    if not cargos:
        cargos = [{'curso': 'Nenhum cargo cadastrado', 'total': 0}]
    
    max_total = max([c['total'] for c in cargos]) if cargos and max([c['total'] for c in cargos]) > 0 else 1
    
    return ft.Container(
        width=320,
        bgcolor="#1E1E2E",
        border_radius=15,
        padding=20,
        content=ft.Column([
            ft.Row([
                ft.Container(
                    content=ft.Icon(ft.Icons.EMOJI_EVENTS, size=24, color=ft.Colors.YELLOW_400),
                    bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.YELLOW_400),
                    border_radius=10,
                    padding=8,
                ),
                ft.Text("Cargos", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Container(expand=True),
                ft.Container(
                    content=ft.Text(f"{len(cargos)} cargos", size=10, color=ft.Colors.GREY_500),
                ),
            ]),
            ft.Divider(color=ft.Colors.GREY_800),
            ft.Column([
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Container(
                                width=30,
                                content=ft.Text(f"{idx+1}º", size=12, weight=ft.FontWeight.BOLD, 
                                               color=ft.Colors.YELLOW_400 if idx == 0 else ft.Colors.GREY_400),
                            ),
                            ft.Text(cargo['curso'][:30] + ('...' if len(cargo['curso']) > 30 else ''), 
                                   size=12, color=ft.Colors.GREY_300, expand=True),
                            ft.Text(str(cargo['total']), size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_400),
                        ], spacing=10, alignment=ft.MainAxisAlignment.START),
                        ft.ProgressBar(
                            value=(cargo['total'] / max_total) if max_total > 0 else 0,
                            color=ft.Colors.BLUE_400,
                            bgcolor=ft.Colors.GREY_800,
                            height=4,
                        ),
                    ], spacing=5),
                    padding=ft.Padding(0, 6, 0, 6),
                ) for idx, cargo in enumerate(cargos[:7])
            ], spacing=8),
        ], spacing=10),
    )


def create_header_card(titulo_concurso):
    """Cria o cabeçalho do dashboard com ID, nome e tipo do concurso"""
    
    id_concurso = "N/A"
    nome_concurso = titulo_concurso
    tipo_concurso = ""
    
    # Tentar extrair ID
    if ' - ' in titulo_concurso:
        partes = titulo_concurso.split(' - ')
        id_concurso = partes[0]
        resto = partes[1] if len(partes) > 1 else ""
    else:
        resto = titulo_concurso
    
    # Tentar extrair tipo (texto entre parênteses)
    if '(' in resto and ')' in resto:
        # Procurar o último parênteses
        inicio = resto.rfind('(')
        fim = resto.rfind(')')
        if inicio != -1 and fim != -1:
            tipo_concurso = resto[inicio:fim+1]
            nome_concurso = resto[:inicio].strip()
        else:
            nome_concurso = resto
    else:
        nome_concurso = resto
    
    return ft.Container(
        width=900,
        bgcolor="#1E1E2E",
        border_radius=15,
        padding=20,
        content=ft.Column([
            ft.Row([
                ft.Container(
                    content=ft.Icon(ft.Icons.DASHBOARD, size=40, color=ft.Colors.BLUE_400),
                    bgcolor="#2A2A3E",
                    border_radius=15,
                    padding=12,
                ),
                ft.Column([
                    ft.Text("Dashboard", size=24, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Row([
                        ft.Container(
                            content=ft.Text(f"ID: {id_concurso}", size=13, color=ft.Colors.BLUE_400, weight=ft.FontWeight.BOLD),
                            bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.BLUE_400),
                            border_radius=10,
                            padding=ft.Padding(8, 4, 8, 4),
                        ),
                        ft.Text("|", size=14, color=ft.Colors.GREY_600),
                        ft.Text(nome_concurso, size=14, color=ft.Colors.GREY_300),
                        ft.Container(
                            content=ft.Text(tipo_concurso, size=11, color=ft.Colors.GREEN_400, weight=ft.FontWeight.BOLD),
                            bgcolor=ft.Colors.with_opacity(0.15, ft.Colors.GREEN_400),
                            border_radius=10,
                            padding=ft.Padding(8, 4, 8, 4),
                        ) if tipo_concurso else ft.Container(),
                    ], spacing=8, wrap=True),
                ], spacing=5, expand=True),
                ft.Container(
                    content=ft.Row([
                        ft.Icon(ft.Icons.UPDATE, size=14, color=ft.Colors.GREY_500),
                        ft.Text("Atualizado", size=10, color=ft.Colors.GREY_500),
                    ], spacing=4),
                    bgcolor="#2A2A3E",
                    border_radius=10,
                    padding=ft.Padding(10, 6, 10, 6),
                ),
            ]),
        ], spacing=10),
    )

# =========================================================
# CARDS DE CIDADE, ESTADO E IDADE
# =========================================================

def create_idade_card(dados_idade):
    """
    Card de distribuição por faixa etária - SEM BARRAS (padrão Nível)
    """
    if not dados_idade:
        return ft.Container(
            width=280,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Icon(ft.Icons.CAKE, size=24, color=ft.Colors.ORANGE_400),
                    ft.Text("Faixa Etária", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Text("Nenhum dado disponível", size=12, color=ft.Colors.GREY_400),
            ], spacing=10),
        )
    
    total = sum(d['total'] for d in dados_idade)
    cores = [
        ft.Colors.BLUE_400, ft.Colors.CYAN_400, ft.Colors.GREEN_400,
        ft.Colors.ORANGE_400, ft.Colors.RED_400, ft.Colors.PURPLE_400
    ]
    
    return ft.Container(
        width=280,
        bgcolor="#1E1E2E",
        border_radius=15,
        padding=20,
        content=ft.Column([
            ft.Row([
                ft.Container(
                    content=ft.Icon(ft.Icons.CAKE, size=24, color=ft.Colors.ORANGE_400),
                    bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.ORANGE_400),
                    border_radius=10,
                    padding=8,
                ),
                ft.Text("Faixa Etária", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                ft.Container(expand=True),
                ft.Container(
                    content=ft.Text(f"Total: {total}", size=10, color=ft.Colors.GREY_500),
                ),
            ]),
            ft.Divider(color=ft.Colors.GREY_800),
            ft.Column([
                ft.Container(
                    content=ft.Row([
                        ft.Container(
                            width=10,
                            height=10,
                            bgcolor=cores[idx % len(cores)],
                            border_radius=5,
                        ),
                        ft.Text(faixa['faixa'], size=11, color=ft.Colors.GREY_300, expand=True),
                        ft.Text(str(faixa['total']), size=13, weight=ft.FontWeight.BOLD,
                               color=cores[idx % len(cores)]),
                        ft.Text(f"({(faixa['total'] / total * 100):.0f}%)", size=9, color=ft.Colors.GREY_500),
                    ], spacing=8),
                    padding=ft.Padding(0, 4, 0, 4),
                ) for idx, faixa in enumerate(dados_idade)
            ], spacing=5),
        ], spacing=10),
    )

def create_cidade_card(cidades):
    """
    Card de distribuição por cidade - TOP 5 (padrão Top Cargos)
    """
    if not cidades:
        return ft.Container(
            width=320,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.LOCATION_CITY, size=24, color=ft.Colors.TEAL_400),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.TEAL_400),
                        border_radius=10,
                        padding=8,
                    ),
                    ft.Text("Cidades", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text("Top 5", size=10, color=ft.Colors.GREY_500),
                    ),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Column([
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Container(
                                    width=30,
                                    content=ft.Text(f"{idx+1}º", size=12, weight=ft.FontWeight.BOLD, 
                                                   color=ft.Colors.YELLOW_400 if idx == 0 else ft.Colors.GREY_400),
                                ),
                                ft.Text(cidade['cidade'][:25] + ('...' if len(cidade['cidade']) > 25 else ''), 
                                       size=12, color=ft.Colors.GREY_300, expand=True),
                                ft.Text(str(cidade['total']), size=14, weight=ft.FontWeight.BOLD, color=ft.Colors.TEAL_400),
                            ], spacing=10, alignment=ft.MainAxisAlignment.START),
                            ft.ProgressBar(
                                value=(cidade['total'] / max([c['total'] for c in cidades[:5]])) if cidades and max([c['total'] for c in cidades[:5]]) > 0 else 0,
                                color=ft.Colors.TEAL_400,
                                bgcolor=ft.Colors.GREY_800,
                                height=4,
                            ),
                        ], spacing=5),
                        padding=ft.Padding(0, 6, 0, 6),
                    ) for idx, cidade in enumerate(cidades[:5])
                ], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Text(f"Total: {sum(c['total'] for c in cidades[:5])} candidatos", 
                           size=9, color=ft.Colors.GREY_500),
                    ft.Container(expand=True),
                    ft.Text(f"{len(cidades[:5])} cidades", size=9, color=ft.Colors.GREY_500),
                ]),
            ], spacing=10),
        )


# Cores para estados
cores_estados = [
    ft.Colors.BLUE_400, ft.Colors.GREEN_400, ft.Colors.ORANGE_400,
    ft.Colors.RED_400, ft.Colors.PURPLE_400, ft.Colors.CYAN_400,
    ft.Colors.PINK_400, ft.Colors.AMBER_400, ft.Colors.TEAL_400,
    ft.Colors.INDIGO_400, ft.Colors.LIME_400, ft.Colors.BROWN_400,
]


def create_estado_card(estados):
    """
    Card de distribuição por estado (UF) - TOP 5 (padrão Top Cargos)
    """
    if not estados:
        return ft.Container(
            width=320,
            bgcolor="#1E1E2E",
            border_radius=15,
            padding=20,
            content=ft.Column([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.MAP, size=24, color=ft.Colors.INDIGO_400),
                        bgcolor=ft.Colors.with_opacity(0.1, ft.Colors.INDIGO_400),
                        border_radius=10,
                        padding=8,
                    ),
                    ft.Text("Estados", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ft.Container(expand=True),
                    ft.Container(
                        content=ft.Text("Top 5", size=10, color=ft.Colors.GREY_500),
                    ),
                ]),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Column([
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Container(
                                    width=30,
                                    content=ft.Text(f"{idx+1}º", size=12, weight=ft.FontWeight.BOLD, 
                                                   color=ft.Colors.YELLOW_400 if idx == 0 else ft.Colors.GREY_400),
                                ),
                                ft.Text(
                                    estado['uf'], 
                                    size=13, 
                                    weight=ft.FontWeight.BOLD,
                                    color=cores_estados[idx % len(cores_estados)], 
                                    width=50
                                ),
                                ft.Container(expand=True),
                                ft.Text(str(estado['total']), size=14, weight=ft.FontWeight.BOLD, 
                                       color=cores_estados[idx % len(cores_estados)]),
                            ], spacing=10, alignment=ft.MainAxisAlignment.START),
                            ft.ProgressBar(
                                value=(estado['total'] / max([e['total'] for e in estados[:5]])) if estados and max([e['total'] for e in estados[:5]]) > 0 else 0,
                                color=cores_estados[idx % len(cores_estados)],
                                bgcolor=ft.Colors.GREY_800,
                                height=4,
                            ),
                        ], spacing=5),
                        padding=ft.Padding(0, 6, 0, 6),
                    ) for idx, estado in enumerate(estados[:5])
                ], spacing=8),
                ft.Divider(color=ft.Colors.GREY_800),
                ft.Row([
                    ft.Text(f"Total: {sum(e['total'] for e in estados[:5])} candidatos", 
                           size=9, color=ft.Colors.GREY_500),
                    ft.Container(expand=True),
                    ft.Text(f"{len(estados[:5])} estados", size=9, color=ft.Colors.GREY_500),
                ]),
            ], spacing=10),
        )