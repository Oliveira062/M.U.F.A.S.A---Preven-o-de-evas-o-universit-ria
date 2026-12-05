# Segurança e proteção de dados no MUFASA

Versão 1.2 · 16/11/2026. Resumo público das medidas de segurança. O detalhamento técnico está em `AUDITORIA_SEGURANCA.md`, disponível para a equipe técnica e o encarregado de dados.

## Acesso

- Cada pessoa entra com login institucional e senha. O aluno entra com a matrícula e a senha; a matrícula sozinha nunca basta.
- Senhas guardadas com bcrypt, nunca em texto. Na primeira entrada, a senha provisória precisa ser trocada.
- Cinco tentativas erradas bloqueiam a conta por 15 minutos. Há também um limite de tentativas por endereço de rede.
- A sessão expira sozinha depois de 30 minutos sem renovação, e sair encerra o acesso na hora.

## Perfis e escopo

- Oito perfis, cada um com o mínimo necessário: aluno, docente, coordenação, núcleo de apoio, setor financeiro, gestão, administração técnica e encarregado de dados.
- O servidor confere o escopo em toda consulta. Um docente só vê as próprias turmas, e o núcleo de apoio só vê os alunos com alerta.
- Gestão e relatórios veem apenas números agregados. Grupos com menos de 5 alunos ficam ocultos para ninguém ser identificado.

## Dados

- Dados de apoio psicossocial e acessibilidade ficam cifrados no banco.
- Cada parte do sistema usa um usuário de banco próprio, com permissão só para o que precisa.
- O assistente Mufa só lê visões preparadas, sem dado de saúde. Quando a IA está ligada, a pergunta vai sem nome, matrícula, CPF, e-mail ou telefone.
- Cruzamentos pelo assistente devolvem só totais e percentuais, nunca a lista de quem tem cada característica.

## Registro e transparência

- Todo acesso a dados de aluno fica numa trilha de auditoria que não pode ser alterada nem apagada.
- O histórico de scores e de alertas também não pode ser alterado: uma mudança gera um registro novo.
- O titular pode pedir acesso, correção ou exclusão dos próprios dados pela página de privacidade. O encarregado de dados acompanha cada pedido.

## Operação

- Cabeçalhos de segurança em todas as respostas, sem detalhes técnicos nos erros. Cada erro mostra um código para o suporte localizar o registro.
- Cópia de segurança diária do banco, com teste de restauração.
- Os serviços reiniciam sozinhos se caírem, e a tela de administração mostra a saúde de cada um.

## Decisão humana

O score indica padrões parecidos com os que costumam anteceder a evasão. Ele não é previsão sobre a pessoa e não pode ser usado para avaliar, selecionar ou conceder benefício. O sistema recomenda; a equipe decide e registra cada ação.
