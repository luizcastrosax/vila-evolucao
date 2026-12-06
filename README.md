# Vila Evolução · Maceió — rede de células

Jogo de exploração livre pelos 50 bairros de Maceió e pelo município de Pilar (ligado por barco), ligado às células reais da Equipe Evolução.

## O que tem
- **Acessos**: administrador (visão geral, aprovação de líderes, todas as fotos e observações) e líderes (a própria célula).
- **Mapa compartilhado**: cada célula é uma casa no bairro dela, com o avatar do líder na porta. Tocar na casa mostra o líder, o dia e o horário, os números dos últimos 30 dias e a posição no ranking.
- **Registro de reunião**: presentes, visitantes, vidas que aceitaram Jesus, observações e até 4 fotos (privadas: só o líder e o admin).
- **Parceiro de Deus e relatório de visitantes**: cada visitante tem uma ficha (nome, WhatsApp, bairro, se aceitou Jesus, pedido de oração e autorização de contato) e um acompanhamento (novo, contato feito, voltou, integrado). O admin exporta a planilha do mês.
- **Premiações**: o Dia perfeito dá itens semanais e o campeão do mês ganha um item lendário permanente, que aparece no avatar do líder no mapa.
- **Instituto de Vencedores**: prédio no Centro do mapa com Quiz do dia (5 perguntas iguais para toda a rede, sorteadas de 42), Ordem dos livros da Bíblia e Quem sou eu? (16 personagens, com pistas). Só a primeira rodada do dia vale XP.
- **Missões do dia**: 3 por dia, sendo 2 sempre ligadas à Palavra (quiz, livros, Quem sou eu?, leitura, sementes ou marcos).
- **Itens raros bíblicos e baú**: itens por nível (do nível 2 ao 25: Túnica de linho, Sandálias do filho pródigo, Cinto de couro de João Batista, Funda de Davi, Melhor roupa do filho pródigo, Vara de Arão, Túnica de José, Espada de Gideão, Éfode de Davi, Lâmpada da virgem prudente, Trombeta de Gideão, Mitra e Peitoral do sumo sacerdote, Rede de Pedro), 8 baús escondidos no mapa (Moeda perdida, Pérola de grande valor, Ramo de oliveira, Vaso de alabastro, Cesto dos pães, Odre novo, Pedra de Ebenézer, Peixe com a moeda em Pilar) e a Estaca da tenda alargada (Isaías 54.2) para quem abre a primeira célula de um bairro. Em “Meu avatar”, o baú permite usar e guardar cada item quando quiser; vale para líderes e administrador.
- **Pilar**: limite oficial do município (malha municipal IBGE 2022). O IBGE não define bairros para Pilar no Censo 2022; os bairros podem ser acrescentados quando houver uma lista com os limites.
- **Igreja Sara Nossa Terra (Sede)** no mapa, com aviso fixo do próximo culto que muda sozinho conforme o dia e a hora, agenda e avisos editáveis pelo administrador.
- **Presença nos cultos**: o líder marca quem da célula foi a cada culto (os nomes ficam salvos para a próxima vez); o admin vê os totais por culto.
- **Recados entre líderes**: ao visitar a casa de outra célula, a visita fica registrada e dá para deixar um recado; o dono vê “Fulano passou por aqui”, o recado e um envelope na casa dele no mapa.
- **Ranking** dos últimos 30 dias: presença média, visitantes, constância e vidas que aceitaram Jesus.
- **Jogo**: movimento livre, bairros a descobrir, sementes da Palavra, 9 marcos com perguntas bíblicas, conversas com visitantes, missões do dia e níveis.

## Modos
- **Demonstração** (`dist/config.js` vazio): dados fictícios salvos só no aparelho, com contas de exemplo (líder `ana@exemplo.com` e admin `admin@exemplo.com`, senha `demo123`).
- **Rede real**: preencha `dist/config.js` com o Supabase. Siga o **SUPABASE.md**.

## Estrutura
- `src/app.html`: código do app. `src/bairros.json` e `src/locations.json`: bairros de Maceió (Censo 2022/IBGE). `src/pilar.json`: contorno de Pilar (malha municipal IBGE 2022), já convertido para as coordenadas do mapa.
- `supabase/schema.sql`: banco, regras de acesso e bucket de fotos.
- `tools/build.py`: gera `dist/` (preserva o `config.js` já preenchido e atualiza os hashes do modo offline).
- `tests/mobile.py`: teste ponta a ponta no modo demonstração (Playwright + Chromium).

## Desenvolvimento
```
python tools/build.py
python -m http.server 8000 --directory dist
python tests/mobile.py dist
```
Na Vercel: Output Directory `dist`, sem comando de build.
