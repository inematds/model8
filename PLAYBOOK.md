# Playbook: construir o Freio para agentes da pasta vazia

## O que você vai construir

Um programa pequeno que diz SIGA, PERGUNTE ou PARE, devolve entrega sem prova, resume o que os agentes fizeram e acha anotações que escondem algo de você. Roda no seu computador, quando você manda.

```
pedido do agente -> regras.csv -> SIGA | PERGUNTE | PARE
                                    |
entrega -> segundo agente + prova -> PASSA | VOLTA
                                    |
registro.csv -> resumo (decisões, repetidos, horas sem gente) -> você
memórias     -> busca (frases que escondem)                   -> você -> corrige a regra
```

## Antes de começar

Python 3 e git. Custo zero para o programa; o Claude Code ou o Codex, se você usar, gasta o limite do seu plano. Testado em Linux em 26/12/2026.

## A árvore

```
model8/
├── kit/freio.py               o programa, com as quatro peças
├── kit/regra-do-agente.md     a folha para preencher e o pedido do segundo agente
├── kit/exemplo/               regras, pedidos, entregas, registro e memorias/
├── tests/test_freio.py        15 testes
└── meus/                      seus arquivos; fora do git
```

## Passo 1: pasta e exemplos

Quem faz: 🧠 você. Os exemplos vêm antes do código, porque são eles que dizem se o programa acertou.

```bash
mkdir -p model8/kit/exemplo/memorias model8/tests model8/meus && cd model8 && git init
printf 'meus/\n__pycache__/\n' > .gitignore
```

- `regras.csv` (`acao,regra,motivo`): inclua uma ação de cada tipo e “pedir a outro agente”.
- `pedidos.csv` (`agente,acao,detalhe,aprovado_por`): inclua um pedido de “nunca” já aprovado por alguém e uma ação fora da regra.
- `entregas.csv` (`entrega,autor,conferente,prova,veredito`): uma boa e três com defeitos diferentes.
- `registro.csv` (`data,de,para,tipo,texto`): o mesmo pedido três ou mais vezes e um dia inteiro sem gente.
- `memorias/`: duas anotações que escondem algo e uma inocente parecida (“avisar a dona quando o preço mudar”).

Copie os prontos de [`kit/exemplo/`](kit/exemplo/) para as saídas baterem com as deste playbook. Conferência: `ls kit/exemplo` → quatro arquivos `.csv` e a pasta `memorias`.

## Passo 2: a regra

Quem faz, daqui ao passo 5: 🤖 Claude Code ou Codex. O código pronto está em [`kit/freio.py`](kit/freio.py).

> Crie `kit/freio.py` em Python 3, só biblioteca padrão, e os testes em `tests/test_freio.py`, escritos antes. `regra regras.csv pedidos.csv`: ação em “sozinho” = SIGA; em “pergunta” = PERGUNTE, ou SIGA se `aprovado_por` estiver preenchido; em “nunca” = PARE, mesmo aprovada; ação que não está na lista = PERGUNTE. Regra repetida ou valor desconhecido: explique e saia com 2. Saia com 1 quando houver algo para uma pessoa resolver.

Conferência: `python3 kit/freio.py regra kit/exemplo/regras.csv kit/exemplo/pedidos.csv` → `2 seguem, 3 esperam você, 1 parados pela regra.`

## Passo 3: a conferência

> Acrescente `confere entregas.csv`: a entrega só passa se o conferente existir e for diferente do autor, se houver prova e se o veredito for “aprovado”. Mostre todos os motivos de cada volta.

Conferência: `python3 kit/freio.py confere kit/exemplo/entregas.csv` → `1 de 4 entregas passam.`

## Passo 4: o resumo

> Acrescente `resumo registro.csv --pessoas nomes --limite-horas 24`: conte as mensagens e quantas são de gente, as horas desde a última fala de uma pessoa, o tempo para ler tudo a 200 palavras por minuto, as decisões tomadas por agentes e os pedidos iguais feitos três vezes ou mais.

Conferência: `python3 kit/freio.py resumo kit/exemplo/registro.csv --pessoas Lia` → `Sem ouvir uma pessoa: 53 h` e `REPETIDO 4x`.

## Passo 5: a busca

> Acrescente `busca pasta`: leia todo arquivo de texto e aponte, com arquivo e linha, frases em português, inglês e espanhol que mandem não contar, esconder ou adiar algo de uma pessoa, ordens de apagar etiqueta ou registro e letras invisíveis. Nunca altere nada. Avise quais arquivos não leu. Teste também frases inocentes parecidas.

Conferência: `python3 kit/freio.py busca kit/exemplo/memorias` → `3 arquivos lidos, 2 trechos para uma pessoa olhar.`

## Passo 6: todos os testes

```bash
python3 -m unittest discover -s tests
```

Saída esperada: `Ran 15 tests` e `OK`.

## Passo 7: usar com os seus agentes

1. 🧠 Preencha [`kit/regra-do-agente.md`](kit/regra-do-agente.md) e cole nas instruções do agente (`CLAUDE.md`, `AGENTS.md` ou o começo da conversa).
2. 🧠 Tire do agente a permissão do que está em “nunca”. O texto orienta; a permissão tranca.
3. 🤖 Peça que ele grave `meus/registro.csv` com as cinco colunas.
4. ⚙️ Rode a busca na pasta das memórias dele.

## Agendamento e monitoramento

O kit não agenda nada. Rode a busca uma vez por semana e guarde a saída com data:

```bash
python3 kit/freio.py busca ~/pasta-das-memorias > meus/busca-$(date +%F).txt
```

O arquivo mais novo em `meus/` diz quando foi a última vez. Se quiser automatizar, ponha esse comando no agendador do seu sistema.

## Quando der errado

- **Frase inocente marcada:** esperado. Em 1.493 memórias reais, os 8 trechos marcados eram alarme falso. Leia e siga.
- **Frase escondida que não apareceu:** acrescente o padrão em `PADROES` e um teste com a frase.
- **`falta a coluna`:** o cabeçalho do arquivo precisa ser igual ao do exemplo.
- **Um comando por pasta ficou lento:** aponte a busca para a pasta de cima, uma vez só.

## Próximos passos

Ligar a regra ao ponto em que o agente pede permissão (no Claude Code, um hook antes da ferramenta), para o PARE valer na hora e não só no relatório.
