"""Paleta y estilo visual único del proyecto.

Se usa igual en Python, Tableau, la web y la presentación.
"""

PALETTE = {
    "primario": "#1F3A5F",     # azul marino: series principales, títulos
    "acento": "#F28C28",       # naranja: lo que el lector debe ver (alertas, recomendación)
    "secundario": "#5B8DB8",   # azul medio: series de comparación
    "positivo": "#2E8B57",     # verde: mejora, meta alcanzada
    "negativo": "#C0392B",     # rojo: pérdida, retraso
    "gris": "#8A8F98",         # contexto, ejes, datos de fondo
    "fondo": "#F7F7F5",
}

SEQUENTIAL = ["#DCE6F0", "#A9C1DA", "#5B8DB8", "#2F5F8A", "#1F3A5F"]

FONT = "Inter, Segoe UI, Arial, sans-serif"


def plotly_template():
    """Plantilla de Plotly con la paleta del proyecto."""
    import plotly.graph_objects as go

    return go.layout.Template(
        layout=dict(
            font=dict(family=FONT, color=PALETTE["primario"], size=13),
            colorway=[PALETTE["primario"], PALETTE["acento"], PALETTE["secundario"],
                      PALETTE["positivo"], PALETTE["gris"]],
            paper_bgcolor="white",
            plot_bgcolor="white",
            xaxis=dict(showgrid=False, linecolor=PALETTE["gris"]),
            yaxis=dict(gridcolor="#E5E5E5", zeroline=False),
            title=dict(x=0, xanchor="left"),
        )
    )
