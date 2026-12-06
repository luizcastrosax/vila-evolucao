# Colocar a Vila Evolução em rede (Supabase + Vercel)

Tempo estimado: 15 minutos. Custo: o plano gratuito do Supabase atende uma rede de células.

## 1. Criar o projeto no Supabase
1. Acesse https://supabase.com, entre com sua conta (pode ser a do Google) e clique em **New project**.
2. Nome: `vila-evolucao`. Região: **South America (São Paulo)**. Crie uma senha forte para o banco e guarde-a.
3. Aguarde o projeto ficar pronto (1–2 minutos).

## 2. Criar as tabelas e as regras de acesso
1. No menu lateral, abra **SQL Editor** → **New query**.
2. Abra o arquivo `supabase/schema.sql` deste pacote, copie tudo, cole e clique em **Run**.
3. Deve aparecer “Success. No rows returned”. Pode rodar de novo no futuro sem perder dados.

O script cria:
- `profiles`: cada pessoa, com o papel **pendente**, **líder**, **administrador** ou **bloqueado**;
- `cells`: uma célula por líder (nome, bairro, dia e horário; **nunca** o endereço);
- `meetings`: as reuniões (presentes, visitantes, quantos aceitaram Jesus e observações);
- `photos` e o bucket privado `fotos`.

## 3. Configurar o login por e-mail e senha
1. **Authentication → Sign In / Providers → Email**: deixe ativado. “Confirm email” ligado é o recomendado (cada líder confirma o e-mail antes de entrar).
2. **Authentication → URL Configuration → Site URL**: coloque o endereço do app na Vercel (ex.: `https://seu-app.vercel.app`).

## 4. Ligar o app ao Supabase
1. Em **Project Settings → API** (ou **Data API**), copie a **Project URL** e a chave **anon public**.
   - A chave `anon` pode ficar no site: as regras do banco é que protegem os dados.
   - **Nunca** use a chave `service_role` no app.
2. Edite `dist/config.js`:
   ```js
   window.VILA_CONFIG = {
     supabaseUrl: 'https://SEU-PROJETO.supabase.co',
     supabaseAnonKey: 'COLE-AQUI-A-CHAVE-ANON'
   };
   ```
3. Publique a pasta `dist` na Vercel (projeto com Output Directory `dist` e sem comando de build).

## Atualizar um banco já criado
Sempre que receber uma versão nova do `schema.sql`, cole o arquivo inteiro de novo no SQL Editor e clique em **Run**. Ele só acrescenta o que falta (por exemplo, a coluna Parceiro de Deus e a tabela de visitantes) e não apaga dados.

## 5. Primeiro acesso
1. **Você** abre o app e clica em **Criar conta**. **A primeira conta criada vira administrador automaticamente.**
2. Envie o link do app para os líderes. Cada um cria a própria conta e fica como **pendente**.
3. No **Painel do administrador**, toque em **Aprovar como líder**.
4. O líder aprovado cadastra a célula (que aparece no mapa) e, depois de cada reunião, registra os números e as fotos.

## Quem vê o quê
| Informação | Líder (outras células) | Líder (própria célula) | Administrador |
|---|---|---|---|
| Casa da célula no mapa, líder, bairro, dia/horário | ✓ | ✓ | ✓ |
| Números (presentes, visitantes, aceitaram Jesus) e ranking | ✓ | ✓ | ✓ |
| Observações da reunião | — | ✓ | ✓ |
| Fotos | — | ✓ | ✓ |
| Valor do Parceiro de Deus | — (vê só se o dia foi perfeito) | ✓ | ✓ |
| Relatório de visitantes (nome, WhatsApp, oração) | — | ✓ | ✓ + planilha CSV |
| Presença nos cultos (nomes e total) | — | ✓ | ✓ (totais por culto) |
| Recados e visitas recebidos na célula | só os que ele mesmo enviou | ✓ | ✓ |
| Agenda dos cultos e avisos da igreja | lê | lê | lê e edita |
| Aprovar, bloquear e promover pessoas | — | — | ✓ |

Cadastros pendentes ou bloqueados não veem nenhuma célula nem número.

## Ranking (últimos 30 dias)
pontos = presença média × 2 + visitantes × 3 + reuniões × 10 (até 5) + vidas que aceitaram Jesus × 25.
Os pesos ficam na função `ranking()` em `src/app.html`; mude e rode `python tools/build.py`.

## Igreja no mapa
- A Sara Nossa Terra (Sede) aparece no mapa no ponto da Rua Dr. Costa Leite (coordenada do CEP 57020-540, base dos Correios/IBGE). É a posição da rua, não do número 115 exato.
- O aviso roxo no topo do mapa mostra sempre o próximo culto, conforme o dia e a hora em Maceió: “Amanhã, terça-feira, tem Culto de Campanha” → “No sábado tem Arena Jovem, até as 19h” → “Amanhã, domingo, tem Culto da Presença de Deus, até as 12h” → “Hoje tem Culto da Família às 18h”.
- O administrador ajusta a agenda (nome, dia, início e fim) e publica avisos com data para sair no **Painel do administrador**. Os avisos aparecem quando o avatar chega à igreja.
- Culto sem horário de fim fica “acontecendo” por 2 horas depois do início; sem horário nenhum, vale o dia inteiro.

## Premiações
- **Dia perfeito**: a reunião tem 1+ vida que aceitou Jesus, 7+ presentes, 1+ visitante e R$ 10+ de Parceiro de Deus. Vale um item da coleção semanal por semana, na ordem: Camisa dourada, Tênis vermelho, Camisa listrada, Boné da célula, Camisa estrelada, Tênis celeste, Camisa arco-íris e Cinto da verdade.
- **Campeão do mês**: a célula em 1º lugar no mês fechado ganha o item lendário daquele mês e fica com ele para sempre. Rodízio a partir de dezembro de 2026: Coroa, Espada do Espírito, Escudo da fé, Manto de Elias, Capacete da salvação, Cajado de pastor, Harpa de Davi e Coroa de louros.
- As premiações são calculadas a partir das reuniões registradas, então ninguém consegue “se dar” um item. Cada líder escolhe quais itens conquistados usar em **Meu avatar**.
- Critérios e itens ficam em `CRIT`, `WEEKLY` e `MONTHLY` no `src/app.html`. O critério do Dia perfeito também está na visão `meeting_stats` do `schema.sql`; se mudar, mude nos dois.

## LGPD e fotos
O envio de foto exige que o líder confirme ter autorização das pessoas (e dos responsáveis, no caso de menores). O WhatsApp do visitante só vira link de contato quando ele autorizou. As fotos ficam num bucket privado e são abertas só por links temporários (1 hora).
