"""Configuração das viagens rastreadas e dos parâmetros do rastreador.

Multi-rota desde 27/08/2026: cada rota tem origem/destino/datas e e-mail
de destino próprios, e roda de forma independente (histórico, alertas e
anti-spam não se misturam entre rotas — ver coluna `rota` em db.py).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class RotaConfig:
    id: str  # slug estável, usado como chave no banco — não mude depois de criar histórico
    origem: str
    destino: str
    data_ida: str
    data_volta: str
    email_env_var: str  # nome da env var (secret do GitHub Actions ou .env local) com o e-mail de destino
    data_volta_flexivel: Optional[str] = None
    variante_flexivel_ativa: bool = False
    # Itinerário de referência (perna de ida): cia + janela de horário de
    # saída fixadas depois de ver os candidatos da primeira rodada real
    # (ver ETAPA "primeira execução" no histórico do projeto). None até
    # decidir — nesse estado só a série mais_barato_da_rodada é usada.
    itinerario_referencia: Optional[dict] = None
    # Modo "dois trechos" (adicionado em 05/11/2026): volta saindo/chegando
    # em lugar diferente da ida (ex: NAT→BSB, depois BSB→REC). Preenchendo
    # volta_origem/volta_destino, a rota deixa de consultar round-trip e
    # passa a rastrear só trechos avulsos (one-way), um por data — o preço
    # da viagem é ida mais barata + volta mais barata. Voo doméstico no
    # Brasil é precificado por trecho, então isso é o que você pagaria
    # comprando as duas passagens separadas.
    volta_origem: Optional[str] = None
    volta_destino: Optional[str] = None
    # Datas alternativas além de data_ida/data_volta (só no modo dois
    # trechos): cada uma vira uma consulta one-way a mais por rodada.
    datas_ida_extras: list[str] = field(default_factory=list)
    datas_volta_extras: list[str] = field(default_factory=list)

    @property
    def dois_trechos(self) -> bool:
        return bool(self.volta_origem and self.volta_destino)

    @property
    def datas_ida(self) -> list[str]:
        return [self.data_ida, *self.datas_ida_extras]

    @property
    def datas_volta(self) -> list[str]:
        return [self.data_volta, *self.datas_volta_extras]

    @property
    def rotulo(self) -> str:
        """'NAT>MCZ' ou, no modo dois trechos, 'NAT>BSB>REC' (ou
        'NAT>BSB / GRU>REC' se a volta não sair de onde a ida chegou)."""
        if not self.dois_trechos:
            return f"{self.origem}>{self.destino}"
        if self.volta_origem == self.destino:
            return f"{self.origem}>{self.destino}>{self.volta_destino}"
        return f"{self.origem}>{self.destino} / {self.volta_origem}>{self.volta_destino}"


MOEDA = "BRL"
PASSAGEIROS_ADULTOS = 1
CLASSE = "economy"

# Rodada em que o e-mail de rotina sai (hora local America/Fortaleza), igual pra todas as rotas.
EMAIL_ROTINA_HORA_LOCAL = 7

MAX_TENTATIVAS_FAST_FLIGHTS = 2
BACKOFF_BASE_SEGUNDOS = 20

# Orçamento do SerpApi (fallback, plano grátis de 250 buscas/mês — estourar não
# cobra nada, só passa a recusar as chamadas). Conta de 19/12/2026, quando o
# Google passou a barrar o fast-flights quase sempre:
#   - uma rodada só precisa de 1 preço de ida + 1 de volta, então o SerpApi é
#     usado no máximo 2x por rodada, só no lado que o fast-flights não pegou;
#   - 3 rodadas/dia (ver cron no workflow) x 2 = 6/dia; 6 x 31 dias = 186/mês,
#     abaixo das 250 mesmo com o fast-flights 100% bloqueado o mês inteiro.
# O teto conta por dia local (não janela móvel de 24h: com o jitter do cron, a
# rodada de ontem às 07:25 entraria na janela de hoje às 07:10 e travaria tudo).
# Em 13/09/2026 um bug mandou tudo pro fallback (~36/dia) e drenou 90% da quota.
MAX_SERPAPI_POR_DIA = 6
# Reserva mínima que nunca é gasta (cobre testes locais que também usam a quota).
SERPAPI_RESERVA_MINIMA = 10

JITTER_ENTRE_CONSULTAS_MIN_S = 15
JITTER_ENTRE_CONSULTAS_MAX_S = 40

# No máximo 1 e-mail de falha por rota a cada X horas — se o Google barrar
# tudo e o SerpApi também falhar, avisa uma vez em vez de toda rodada.
ANTI_SPAM_FALHA_HORAS = 20

ANTI_SPAM_HORAS = 4

ROTAS: list[RotaConfig] = [
    RotaConfig(
        # Carnaval 2027 (adicionada em 29/11/2026): NAT→BHZ em 05 ou 06/02,
        # volta em 14/02. Usa o modo "dois trechos" pra comparar as duas
        # datas de ida como trechos avulsos, numa rota e num e-mail só.
        id="natal_bh_fev2027",
        origem="NAT",
        destino="BHZ",
        data_ida="2027-02-05",
        datas_ida_extras=["2027-02-06"],
        volta_origem="BHZ",
        volta_destino="NAT",
        data_volta="2027-02-14",
        email_env_var="EMAIL_DESTINO_3",
    ),
]
