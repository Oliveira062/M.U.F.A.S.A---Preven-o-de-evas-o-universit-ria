import html

import streamlit as st

import sessao
import ui

GLOSSARIO = [
    ("Score de risco", "Número de 0 a 100 que resume os sinais de risco de evasão de um aluno. Quanto maior, mais "
                       "sinais. Vem de um modelo de pesos fixos e explicáveis (SRS, Anexo A), não de uma previsão "
                       "estatística sobre a pessoa."),
    ("Faixas de risco", "Baixo (até 25), Moderado (até 50), Alto (até 75) e Crítico (acima de 75), com os cortes vigentes. As faixas sempre "
                        "aparecem com cor, ícone e nome."),
    ("Fator", "Cada sinal que entra no score: notas, frequência, reprovações, trabalho, deslocamento, renda e outros. "
              "A ficha mostra quanto cada fator pesou."),
    ("Sobreposição", "Regra de segurança que sobe o nível mesmo com score menor, por exemplo 15 dias sem presença."),
    ("Completude", "Quanto dos dados do aluno estava disponível no cálculo. Abaixo de 70%, o score é parcial."),
    ("Tendência", "Se o score melhorou, ficou estável ou piorou em relação aos cálculos anteriores."),
    ("Alerta", "Aviso criado automaticamente quando o aluno entra em Alto ou Crítico. Tem prazo, responsável e "
               "histórico de ações."),
    ("Prazo do alerta", "Crítico: 48 horas para a primeira ação. Alto: 5 dias úteis. Sem ação no prazo, o alerta "
                        "fica vencido e a coordenação é avisada."),
    ("Fila", "Lista dos alertas abertos, do mais urgente para o menos urgente."),
    ("NAE", "Núcleo de apoio ao estudante. Recebe os alertas atribuídos e cuida do contato com o aluno."),
    ("Situação da matrícula", "Ativa, trancada, evadida, transferida ou concluída. Fora de Ativa, o score para de "
                              "ser recalculado e os alertas abertos são encerrados."),
    ("Decisão humana", "O sistema recomenda; quem decide e registra cada ação é a equipe. Nenhuma decisão sobre o "
                       "aluno é tomada só pelo score."),
    ("Segundo fator", "Código de 6 dígitos de um aplicativo autenticador, pedido no login do aluno além da senha."),
]

O_QUE_FAZER = {
    "COORDENACAO": [
        "Abra a fila de alertas pelo menu ou pelo sino e comece pelos críticos e pelos vencidos.",
        "Confira se o alerta tem responsável. Se não tiver, use \"Distribuir\" ou atribua a alguém do NAE.",
        "Abra a ficha do aluno: veja os fatores que mais pesaram e a linha do tempo das ações.",
        "Registre cada contato como ação. Ao encerrar, informe a causa e o desfecho.",
        "Se o aluno saiu do curso, marque a situação da matrícula na ficha: os alertas param.",
    ],
    "NUCLEO_APOIO": [
        "Em \"Meus alertas\", comece pelos críticos e pelos que estão perto do prazo.",
        "Leia na ficha os fatores e o contexto socioeconômico antes do contato.",
        "Registre cada tentativa de contato como ação, mesmo sem retorno.",
        "Ao encerrar, informe causa, desfecho e o que foi feito.",
    ],
    "DOCENTE": [
        "Em \"Minhas turmas\", veja quem está em risco em cada turma.",
        "Se discordar da classificação de um aluno, marque a divergência com uma justificativa.",
        "Você pode registrar uma ação pedagógica no alerta do aluno.",
    ],
    "FINANCEIRO": [
        "Você vê só os alunos com fator financeiro no alerta aberto.",
        "Registre no alerta o encaminhamento ou a orientação financeira feita.",
    ],
    "DIRECAO": [
        "O painel institucional mostra só números agregados; grupos com menos de 5 alunos ficam ocultos.",
        "Use \"Turmas e professores\" para ver onde o risco está concentrado.",
    ],
    "ALUNO": [
        "O nível de risco é um sinal de apoio, não uma nota nem uma punição.",
        "Em \"Meus indicadores\", veja o que mais pesou e as dicas para melhorar.",
        "Em \"Apoio\", peça atendimento ao núcleo de apoio quando precisar.",
        "Discorda da sua classificação? Use \"Contestar\" no seu painel.",
    ],
    "ADMIN": [
        "Acompanhe as cargas de dados e os registros técnicos.",
        "Redefina senha ou segundo fator de quem perdeu o acesso em \"Usuários\".",
    ],
    "ENCARREGADO_DADOS": [
        "Acompanhe a trilha de auditoria e os pedidos dos titulares dentro do prazo de 15 dias.",
        "Veja as avaliações das respostas do assistente para revisar respostas ruins.",
    ],
}

FAQ = {
    "comum": [
        ("Por que o score mudou?", "Ele é recalculado sempre que entram notas, frequência ou atividades novas. A "
                                   "ficha mostra a data do cálculo e o histórico."),
        ("O score decide alguma coisa sozinho?", "Não. Ele só organiza a fila. Toda decisão é de uma pessoa da "
                                                 "equipe, registrada com nome e data."),
        ("Quem vê os dados de renda e saúde?", "Só o núcleo de apoio vê os valores. A coordenação vê uma faixa "
                                               "qualitativa; docentes não veem esses dados."),
        ("Recarreguei a página. Preciso entrar de novo?", "Não, desde que a sessão de 30 minutos não tenha "
                                                          "expirado. Ao sair, a sessão é encerrada no servidor."),
    ],
    "ALUNO": [
        ("Meu nível está Alto. E agora?", "É um convite para conversar. Veja os fatores em \"Meus indicadores\" e, "
                                          "se quiser, peça apoio. Ninguém é punido pelo nível."),
        ("Perdi o celular do autenticador.", "Use um dos códigos de recuperação guardados na ativação. Sem eles, "
                                            "peça à administração para redefinir o segundo fator."),
    ],
    "COORDENACAO": [
        ("O que é \"O que mudou desde ontem\"?", "Mostra quem subiu de faixa, quem saiu de Crítico e quais alertas "
                                                 "venceram nas últimas 24 horas."),
        ("Por que há alertas sem responsável?", "Cada pessoa do NAE tem um teto de alertas abertos (parâmetro "
                                                "TETO_ALERTAS_RESPONSAVEL). Quando todos chegam ao teto, o alerta "
                                                "espera na fila."),
    ],
    "NUCLEO_APOIO": [
        ("Posso devolver um alerta?", "Peça à coordenação para reatribuir. O histórico de ações continua no alerta."),
    ],
}


def pagina():
    perfil = st.session_state.get("perfil") or "ALUNO"
    ui.cabecalho("Ajuda", "Glossário, o que fazer com um alerta e perguntas frequentes do seu perfil", "Como usar")
    esquerda, direita = st.columns([1.5, 1], gap="medium")
    with esquerda:
        with ui.secao("O que fazer", chave="ajuda_fazer"):
            passos = O_QUE_FAZER.get(perfil, [])
            st.markdown("<ol class='mf-ajuda-passos'>" + "".join(f"<li>{html.escape(p)}</li>" for p in passos)
                        + "</ol>", unsafe_allow_html=True)
        with ui.secao("Perguntas frequentes", chave="ajuda_faq"):
            for pergunta, resposta in FAQ.get(perfil, []) + FAQ["comum"]:
                with st.expander(pergunta):
                    st.write(resposta)
    with direita:
        with ui.secao("Glossário", chave="ajuda_glossario"):
            st.markdown("<dl class='mf-glossario'>" + "".join(
                f"<dt>{html.escape(t)}</dt><dd>{html.escape(d)}</dd>" for t, d in GLOSSARIO) + "</dl>",
                unsafe_allow_html=True)
        with ui.secao("Tour de apresentação", chave="ajuda_tour"):
            st.caption("Mostra de novo os balões com o sino, a fila e a Mufa.")
            if st.button("Ver o tour de novo", icon=":material/tour:", key="rever_tour"):
                st.session_state["tour_forcar"] = True
                sessao.avisar("O tour começa em instantes.", ":material/tour:")
                st.rerun()
