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

## Turmas e ranking (versão 1.5.0)

- **Turma contra turma:** percentual de prazos do mês cumpridos no prazo, por turma do curso. Só contam prazos já vencidos ou já entregues, para uma entrega que vence amanhã não derrubar a turma. Turmas com menos alunos que o mínimo do grupo (parâmetro `MINIMO_GRUPO`, 5) não aparecem. O aluno vê o top 10 do curso e a posição das próprias turmas. No começo do mês, enquanto não há prazo vencido, aparece o resultado fechado do mês anterior.
- **Meta Alcateia:** turma que fecha o mês com 85% ou mais de entregas no prazo dá a conquista "Alcateia" e o título "da Alcateia" a todos os alunos dela.
- **Ranking da temporada:** opcional. O aluno entra com um apelido de 3 a 20 caracteres, sem nome, matrícula ou palavrão, e pode sair quando quiser (o apelido é apagado). Mostra o top 10 e as 2 posições acima e abaixo do aluno, pelo XP ganho na temporada. Só aparece com 5 participantes ou mais no curso. Menores de 18 anos e alunos com vínculo encerrado ficam fora.
- **Visão da equipe ("Jornada nas turmas"):** docente vê as suas turmas, coordenação as do curso e direção todas. Mostra apenas o percentual no prazo do mês e do anterior, a variação e quantos alunos estão na Jornada. Ninguém da equipe vê XP, nível, apelido ou ranking de um aluno.

## Onde está no código

| Parte | Arquivo |
|---|---|
| Regras puras (XP, níveis, ofensiva, conquistas, missões, cosméticos) | `app/jornada/regras.py` |
| Leitura e gravação no banco | `app/jornada/servico.py` |
| Rodada diária e avisos no sino | `app/jornada/diaria.py`, chamada pelo serviço de cálculo |
| Rotas | `app/api/rotas_jornada.py`: `GET /api/v1/aluno/jornada`, `POST /semana`, `POST /visto`, `PUT /visual`, `PUT /preferencias`, `GET /turmas`, `GET` e `PUT /ranking`; equipe: `GET /api/v1/jornada/turmas` |
| Turmas, Alcateia e ranking | `app/jornada/turmas.py` |
| Banco | `sql/migracoes/016_jornada_do_leao.sql` e `017_jornada_turmas_e_ranking.sql` |
| Telas | `painel/paginas/jornada.py` (aluno e "Jornada nas turmas" da equipe) e o desenho do leão em `painel/jornada_visual.py` |
| Testes | `testes/teste_jornada.py` |

## Próximas fases (ainda não feitas)

- **Restante da Fase 2:** aviso por e-mail.
- **Fase 3:** Arena da Savana, RPG de turnos offline com equipamentos e bosses (desenho em revisão com o João; o desempenho libera só variedade e visual, nunca força), certificado por nível, app Android e entregas reais vindas do Open LMS.
