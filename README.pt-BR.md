# brpii

**Encontre e mascare dados pessoais brasileiros em textos e planilhas, antes de compartilhar ou
mandar para uma IA.**

[English](README.md)

Chamados de suporte, planilhas e conversas no Brasil estão cheios de CPFs, telefones e nomes. A
LGPD pede que as empresas protejam esses dados, e colar tudo num chatbot virou o novo jeito de
vazar. As ferramentas genéricas de dados pessoais são feitas para o inglês e não entendem o que é
daqui: dígitos verificadores de CPF e CNPJ, o novo CNPJ alfanumérico, `(11) 98765-4321`, CEP,
cartão do SUS, título de eleitor, placas, "Maria Aparecida da Silva" e "JOSE CARLOS DE OLIVEIRA
FILHO".

O brpii encontra esses dados, diz **por que** marcou cada um e mascara em três estilos:

| Estilo | `CPF 529.982.247-25` e `Maria Aparecida da Silva` viram |
|---|---|
| `label` | `[CPF]`, `[NOME]` (com `--lang pt-BR`) |
| `partial` | `***.982.247-**` (o padrão do gov.br); telefones mantêm o DDD e os 4 últimos dígitos |
| `pseudonym` | `135.387.118-52`, `Renata Mendes da Nunes`: dados falsos do mesmo tipo e formato, com **dígitos verificadores válidos**, gerados a partir de uma chave secreta. O mesmo valor sempre vira o mesmo dado falso, então cruzamentos entre planilhas continuam funcionando |

## Resultados

**Documentos reais, anotação independente.** Nomes de pessoas no conjunto de teste do
[LeNER-Br](https://github.com/peluz/lener-br) (processos judiciais brasileiros anotados pela
UnB, licença MIT): 466 nomes em 11 documentos que o brpii nunca viu durante os ajustes.

| | revocação (nome inteiro mascarado) | precisão |
|---|---|---|
| brpii, antes dos ajustes | 66,1% | 95,6% |
| **brpii 0.1** | **74,7%** | **95,3%** |

As regras foram ajustadas só nos conjuntos de desenvolvimento e treino do LeNER-Br. O teste foi
medido três vezes, uma após cada ajuste, sem nunca olhar os erros dele. A revocação é estrita:
um nome só conta se for coberto por inteiro, porque mascarar metade de um nome vaza o resto.

**Uma segunda base, sem nenhum ajuste.** Pessoas no
[UlyssesNER-Br](https://github.com/Convenio-Camara-dos-Deputados/ulyssesner-br-propor) (projetos
de lei da Câmara dos Deputados, PROPOR 2022): 401 nomes em 150 documentos, medidos uma única vez,
depois de todos os ajustes (`python benchmarks/ulysses.py --download`).

| | revocação (nome inteiro) | ao menos em parte | precisão |
|---|---|---|---|
| brpii 0.1 | 72,8% | 76,1% | 92,7% |

Um tipo de texto diferente (projetos de lei, assinaturas, autoridades citadas) ficou a dois ou
três pontos do teste do LeNER-Br, sinal de que as regras de nomes não foram moldadas para uma
base só. E confirma o limite: cerca de um nome em cada quatro ainda não é mascarado por inteiro.

**Mensagens geradas** (`python benchmarks/run.py`): em 1.200 mensagens de suporte, formulários e
conversas, com números de pedido, protocolos, valores e datas como pegadinhas, o brpii teve
revocação e precisão de 100%, contra 45% e 60% das expressões regulares que a maioria dos
sistemas usa. Trate esse número como teste de regressão, não como prova: a mesma pessoa escreveu
os modelos de mensagem e o detector.

## Instalação e uso

```bash
pip install "brpii[mcp]"   # ou só: pip install brpii
brpii scan chamado.txt --lang pt-BR
brpii scan clientes.csv
brpii redact clientes.csv --style pseudonym --key "$BRPII_KEY" -o compartilhar.csv
```

Com agentes de IA: `claude mcp add brpii -- brpii mcp`, e peça *"Antes de resumir esta
planilha, mascare os dados pessoais com pseudônimos."*

## Limitações

- Em textos difíceis (processos judiciais), cerca de um em cada quatro nomes não é mascarado por
  inteiro. Nomes todos em minúsculas não são detectados. Revise antes de publicar algo sensível.
- RG não é detectado (não tem dígito verificador nacional).
- O brpii reduz o risco, mas sozinho não torna uma base anônima perante a LGPD.

## Licença

MIT
