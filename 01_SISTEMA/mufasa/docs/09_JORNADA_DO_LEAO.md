# Jornada do Leão

Gamificação do portal do aluno, aprovada pelo João em 05/12/2026 (versão 1.4.0). O objetivo é incentivar o hábito de cumprir prazos sem expor nem constranger ninguém.

## Princípios

1. **XP por hábito, nunca por nota.** Quem tem dificuldade também consegue subir.
2. **Só o aluno vê.** Coordenação, núcleo, docentes e direção recebem 403 na rota da Jornada.
3. **Não mexe no risco.** O XP não entra no score do Anexo A do SRS.
4. **Perdão embutido.** Patas de descanso e semanas protegidas por imprevisto registrado no núcleo.
5. **Cosmético é só cosmético.** Os visuais mostram a dedicação e não dão vantagem.

## Como o XP é ganho

| Ação | XP | Origem do dado |
|---|---|---|
| Entregar no prazo | 20 | `atividades_aluno.entregue_em <= prazo_em` |
| Bônus por entregar com 2 dias ou mais de antecedência | 10 | idem |
| Entregar atrasada, mas entregar | 5 | idem |
| Semana com frequência em dia em todas as disciplinas | 30 | `matriculas.frequencia_pct` maior ou igual a `FREQUENCIA_MINIMA`, uma vez por semana |
| Abrir "Minha semana" | 5 | botão na tela, uma vez por semana |
| Atendimento realizado com o apoio | 25 | `agendamentos.situacao = 'REALIZADO'` |
| Missão da semana cumprida | 40 (planejar: 20) | `jornada_missoes` |
| Conquista | 50 | `jornada_conquistas` |

Teto de 150 XP por dia para entregas e hábitos. Missões e conquistas ficam fora do teto. Cada XP é um evento com chave única (`entrega:<id>`, `presenca:<semana>`, `missao:<id>`), por isso recalcular nunca duplica pontos.

## Níveis

Filhote (0), Jovem Leão (300), Caçador (800), Guardião (1.500) e Rei da Savana (2.500). A temporada segue o semestre (janeiro a junho, julho a dezembro): o nível fica e o XP da temporada recomeça.

## Ofensiva

- Uma semana com prazos conta quando todas as entregas daquela semana foram feitas no prazo.
- Semana sem prazo não conta nem quebra.
- Semana com pendência: se houver alerta com ação do núcleo naquela semana e causa de imprevisto (financeira, trabalho, saúde, familiar ou transporte), fica **protegida**; senão gasta uma **pata de descanso** (2 por mês, só quando a ofensiva é maior que zero); sem pata, a ofensiva volta a zero.

## Missões da semana

Geradas na primeira atualização de cada semana, a partir dos dados do aluno:

1. A próxima entrega da semana; se não houver, a atividade atrasada mais antiga; se não houver, entregar algo com antecedência.
2. Não faltar na disciplina com frequência mais perto do mínimo (menos de 10 pontos acima); senão, a segunda entrega da semana, recuperar uma atrasada, antecipar uma entrega ou fechar a semana com tudo no prazo.
3. Abrir "Minha semana".

## Conquistas

Primeiro passo, Semana perfeita, Mês perfeito, Madrugador, Voltou com tudo, Pediu ajuda, Presença de ferro, Rugido constante e Planejador. Regras em `app/jornada/regras.py`.

## Recompensas cosméticas

| Categoria | Itens e como liberar |
|---|---|
| Juba | Dourada e Caramelo (início), Canela (Jovem Leão), Noite (Caçador), Fogo (ofensiva de 4), Aurora (Mês perfeito), Neve real (Rei da Savana) |
| Acessório | Nenhum e Capelo (início), Óculos (Jovem Leão), Flor do cuidado (Pediu ajuda), Faixa de herói (Voltou com tudo), Fone de foco (Presença de ferro), Coroa (Rei da Savana) |
| Moldura | Simples (início), Bronze, Prata, Ouro (níveis 2 a 4), Chamas (Rugido constante), Real (Rei da Savana) |
| Fundo | Creme (início), Savana (Jovem Leão), Manhã clara (Madrugador), Noite estrelada (Guardião), Aurora (Mês perfeito) |
| Título | Nome do nível e Curioso (início), Pontual, Madrugador, Coração valente, Incansável, Estrategista e Lenda da savana |

A API recusa (422) qualquer item ainda bloqueado.

## Onde está no código

| Parte | Arquivo |
|---|---|
| Regras puras (XP, níveis, ofensiva, conquistas, missões, cosméticos) | `app/jornada/regras.py` |
| Leitura e gravação no banco | `app/jornada/servico.py` |
| Rodada diária e avisos no sino | `app/jornada/diaria.py`, chamada pelo serviço de cálculo |
| Rotas | `app/api/rotas_jornada.py`: `GET /api/v1/aluno/jornada`, `POST /semana`, `POST /visto`, `PUT /visual`, `PUT /preferencias` |
| Banco | `sql/migracoes/016_jornada_do_leao.sql` |
| Tela | `painel/paginas/jornada.py` e o desenho do leão em `painel/jornada_visual.py` |
| Testes | `testes/teste_jornada.py` |

## Próximas fases (ainda não feitas)

- **Fase 2:** turma contra turma por percentual de entregas no prazo (só turmas com 5 alunos ou mais), meta coletiva "Alcateia", ranking individual opcional com apelido (top 10 e as 2 posições perto do aluno, menores de 18 fora), visão agregada para docente e coordenação e aviso por e-mail.
- **Fase 3:** minigame de batalha (classes, itens, vida, mana e magias, todos equilibrados: o XP libera só visuais e variedade, decidido pelo João), certificado por nível, app Android e entregas reais vindas do Open LMS.
