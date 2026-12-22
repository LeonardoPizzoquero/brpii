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

**Documentos reais, anotados por pesquisadores.** Nomes de pessoas, o detector mais difícil:

| base | nomes | | nome inteiro mascarado | precisão |
|---|---|---|---|---|
| [LeNER-Br](https://github.com/peluz/lener-br), teste (processos judiciais, UnB) | 233 | brpii 0.1 | 74,7% | 95,3% |
| | | **brpii 0.2** | **87,1%** | **98,1%** |
| [UlyssesNER-Br](https://github.com/Convenio-Camara-dos-Deputados/ulyssesner-br-propor) (projetos de lei, Câmara) | 401 | brpii 0.1 | 72,8% | 92,7% |
| | | **brpii 0.2** | **92,8%** | **92,5%** |

O que mantém esses números honestos:

- Um nome só conta se for coberto por inteiro, porque mascarar metade de um nome vaza o resto.
- As regras foram ajustadas só nos conjuntos de desenvolvimento e treino do LeNER-Br. O teste foi
  medido três vezes para a 0.1, uma para aprovar o candidato evoluído e uma para a 0.2, sem ninguém
  olhar os erros.
- O UlyssesNER-Br nunca entrou no ajuste: uma medição para a 0.1 e uma para a 0.2, com o código já
  congelado.
- As regras da 0.2 foram encontradas por um agente de IA
  ([evolab](https://github.com/LeonardoPizzoquero/evolab), 60 gerações) e reescritas à mão em cerca
  de um quarto do tamanho. O agente nunca viu os documentos de teste, mas as duas bases são
  públicas, e um modelo de linguagem pode ter passado por elas no treinamento.
- *Correção*: o README da 0.1 falava em 466 nomes em 11 documentos no LeNER-Br. O download traz um
  arquivo que repete o conjunto inteiro, e cada nome era contado duas vezes: são 233 nomes em 10
  documentos. As porcentagens da 0.1 são as mesmas dos dois jeitos.

Para reproduzir: `python benchmarks/lener.py --download` e `python benchmarks/ulysses.py --download`.

**Mensagens geradas** (`python benchmarks/run.py`): em 1.200 mensagens de suporte, formulários e
conversas, com números de pedido, protocolos, valores e datas como pegadinhas, o brpii teve
revocação e precisão de 100%, contra 45% e 60% das expressões regulares que a maioria dos
sistemas usa. Trate esse número como teste de regressão, não como prova: a mesma pessoa escreveu
os modelos de mensagem e o detector.

### Com um modelo neural

Um modelo de NER treinado lê a frase em vez de procurar nomes em listas. Medimos cinco modelos,
sozinhos e somados às regras; a tabela completa está no [README em inglês](README.md#with-a-neural-model).
O modelo escolhido e a regra de aceite foram definidos antes de rodar os testes, uma única vez:

| | LeNER-Br: nome inteiro / precisão | UlyssesNER-Br: nome inteiro / precisão |
|---|---|---|
| brpii 0.2 (regras) | 87,1% / 98,1% | 92,8% / 92,5% |
| [anonimato-ner-ptbr](https://huggingface.co/inples-tech/anonimato-ner-ptbr) sozinho | 97,4% / 96,7% | 95,3% / 97,3% |
| **brpii 0.3 com `--ner`** (regras + modelo) | **97,4% / 96,3%** | **97,3% / 91,3%** |

- **Sozinho, o modelo já acha mais nomes que as regras.** A soma é a que mais mascara sem perder muita
  precisão.
- O LeNER-Br favorece esse modelo, treinado em outros documentos da mesma base. O UlyssesNER-Br é o
  teste mais justo.
- As duas bases são de textos formais. Não temos conversas nem planilhas reais anotadas.
- As regras leem cerca de 136 mil palavras por segundo, e o modelo, 2 mil. Por isso ele é opcional.

## Instalação e uso

```bash
pip install "brpii[mcp]"   # ou só: pip install brpii
brpii scan chamado.txt --lang pt-BR
brpii scan clientes.csv
brpii redact clientes.csv --style pseudonym --key "$BRPII_KEY" -o compartilhar.csv
```

Para usar também o modelo de nomes (pacotes maiores e 110 MB baixados uma vez):

```bash
pip install "brpii[ner]"
brpii ner-download --lang pt-BR
brpii redact chamado.txt --ner --lang pt-BR
```

O modelo roda no seu computador: só o `ner-download` acessa a rede, e o texto nunca é enviado.

Com agentes de IA: `claude mcp add brpii -- brpii mcp`, e peça *"Antes de resumir esta
planilha, mascare os dados pessoais com pseudônimos."*

## Limitações

- Em textos difíceis, de 7% a 13% dos nomes não são mascarados por inteiro, cerca de 3% com `--ner`
  (veja os resultados).
  Nomes todos em minúsculas não são detectados. Revise antes de publicar algo sensível.
- RG não é detectado (não tem dígito verificador nacional).
- O brpii reduz o risco, mas sozinho não torna uma base anônima perante a LGPD.

## Licença

MIT. O modelo opcional é baixado da página dos autores e tem licença própria (Apache-2.0).
