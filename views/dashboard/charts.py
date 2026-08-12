# views/dashboard/charts.py
import flet as ft

def create_gender_chart(candidatos_por_sexo):
    """Cria o gráfico de distribuição por sexo"""
    total = candidatos_por_sexo['M'] + candidatos_por_sexo['F']
    percent_m = (candidatos_por_sexo['M'] / total * 100) if total > 0 else 0
    percent_f = (candidatos_por_sexo['F'] / total * 100) if total > 0 else 0
    
    return ft.Container(
        width=200,
        bgcolor="#1E1E2E",
        border_radius=15,
        padding=15,
        content=ft.Column([
            ft.Text("Distribuição por Sexo", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
            ft.Divider(color=ft.Colors.GREY_800),
        ], spacing=10),
    )

def create_nivel_chart(inscritos_por_nivel):
    """Cria o gráfico de inscritos por nível com cores diferentes para cada nível"""
    total = sum(nivel['total'] for nivel in inscritos_por_nivel)
    
    cores = {
        'FUNDAMENTAL': ft.Colors.RED_400,
        'MEDIO': ft.Colors.BLUE_400,
        'SUPERIOR': ft.Colors.GREEN_400,
        'SUPERIOR MAGISTERIO': ft.Colors.PURPLE_400,
        'TECNICO': ft.Colors.CYAN_400,
        'FUNDAMENTAL COMPLETO': ft.Colors.RED_400,
        'FUNDAMENTAL INCOMPLETO': ft.Colors.BLUE_400,
    }
    
    cores_alternativas = [
        ft.Colors.AMBER_400,
        ft.Colors.TEAL_400,
        ft.Colors.INDIGO_400,
        ft.Colors.PINK_400,
        ft.Colors.LIME_400,
    ]
    
    def get_cor_nivel(nivel, index):
        nivel_upper = nivel.upper()
        for key, color in cores.items():
            if key.upper() == nivel_upper:
                return color
        return cores_alternativas[index % len(cores_alternativas)]
    
    return ft.Container(
        width=200,
        bgcolor="#1E1E2E",
        border_radius=15,
        padding=10,
        content=ft.Column([
            ft.Text("Inscritos por Nível", size=16, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
            ft.Divider(color=ft.Colors.GREY_800),
            ft.Container(height=5),
            ft.Column([
                ft.Column([
                    ft.Row([
                        ft.Text(nivel['nivel'], size=11, color=ft.Colors.GREY_300, width=110),
                        ft.Text(str(nivel['total']), size=11, weight=ft.FontWeight.BOLD, 
                               color=get_cor_nivel(nivel['nivel'], idx)),
                    ]),
                    ft.ProgressBar(
                        value=(nivel['total'] / total) if total > 0 else 0,
                        color=get_cor_nivel(nivel['nivel'], idx),
                        bgcolor=ft.Colors.GREY_800,
                        height=6,
                    ),
                    ft.Text(f"{((nivel['total'] / total) * 100):.1f}%" if total > 0 else "0%", 
                           size=9, color=ft.Colors.GREY_500),
                ], spacing=3) for idx, nivel in enumerate(inscritos_por_nivel)
            ], spacing=10),
        ]),
    )