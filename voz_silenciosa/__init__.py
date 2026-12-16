"""voz-silenciosa: simulação educativa de "fala silenciosa" por sinais de músculo (EMG) SINTÉTICOS.

Dados simulados — não lê músculo de verdade; não é dispositivo médico.
"""
__version__ = "0.1.0"

TAXA = 1000        # amostras por segundo
CANAIS = 4         # sensores
DURACAO = 1.2      # segundos por exemplo

FRASES = [
    "sim", "não", "água", "ajuda", "estou bem", "obrigado",
    "dor", "banheiro", "frio", "calor", "chama alguém", "quero dormir",
]
