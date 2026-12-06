"""MUFASA: monitoramento de risco de evasao (API, chat, servico de calculo)."""

# Versao do sistema: aparece no /saude, no diagnostico e nos registros.
# Mude a cada entrega (ver docs/05_EVOLUCAO_E_DIAGNOSTICO.md).
__version__ = "1.6.2"

from app import chave_dados as _chave_dados
from app.banco_alvo import aplicar as _aplicar_banco

_aplicar_banco()
