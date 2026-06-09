# Casamento Aproximado de Padrões com Algoritmos Genéticos

Localiza, dentro de um texto extenso (um trecho de **Dom Casmurro**, de Machado
de Assis), o recorte mais semelhante a um padrão informado — tolerando
substituições, inserções e deleções de caracteres. A busca é feita por um
**Algoritmo Genético (AG)** e sua corretude é verificada contra uma **busca
exaustiva** que devolve o ótimo global verdadeiro.

> Trabalho N3 — Algoritmos Avançados · Centro Universitário Católica de Santa Catarina
> Gabriel Rocha · Pablo Schuller · Nicolas Kasteller · Profa. Beatriz M. Reichert

---

## Visão geral

Cada indivíduo é um cromossomo **`(início, comprimento)`** que recorta um trecho
do texto. A aptidão (fitness) é a similaridade entre o trecho e o padrão:

```
similaridade = 1 − distância_de_Levenshtein(trecho, padrão) / maior_comprimento
```

A distância de Levenshtein conta o número mínimo de edições (inserção, deleção,
substituição) — exatamente as variações que o problema admite. A normalização
pelo maior comprimento mantém o valor em `[0, 1]`, lido como porcentagem.

O comprimento variável (janela de ±8 em torno do tamanho do padrão) permite que
o recorte cresça ou encolha para absorver inserções e deleções.

---

## Estrutura do repositório

| Arquivo | O que é |
|---|---|
| `casamento_padroes.py` | **Algoritmo genético** — a solução principal. |
| `busca_exaustiva.py` | **Busca exaustiva (força bruta)** — avalia todas as posições e comprimentos e devolve o ótimo global verdadeiro (gabarito). |
| `comparacao_parametros.py` | **Estudo de parâmetros** — varre população, gerações e taxa de mutação e mede o efeito de cada um. |
| `comparacao_*.csv` | Resultados das varreduras (gerados pelo script acima), prontos para gráficos. |
| `explicacao_operadores_geneticos.md` | Explicação detalhada dos operadores genéticos. |
| `dom_casmurro.txt` | Texto-fonte (~34 mil caracteres). |

Requisitos: **Python 3** apenas (biblioteca padrão; nenhuma dependência externa),
para garantir execução direta na plataforma JDoodle.

---

## Como executar

O primeiro argumento é o arquivo; os demais formam o padrão buscado.

### Algoritmo genético

```bash
python casamento_padroes.py dom_casmurro.txt A casa em que moro é própria
```

```
Padrão buscado: A casa em que moro é própria
Melhor indivíduo encontrado: A casa em que moro é própria
Porcentagem de similaridade: 100,00%
```

> No JDoodle: selecione Python 3, envie `dom_casmurro.txt` e coloque no campo
> *Command Line Arguments* o nome do arquivo seguido do padrão.

### Busca exaustiva (gabarito)

Mesma interface do AG; devolve o ótimo global comprovado:

```bash
python busca_exaustiva.py dom_casmurro.txt A casa em que moro é própria
```

### Comparação de parâmetros

```bash
python comparacao_parametros.py                 # varreduras padrão (gera os .csv)
python comparacao_parametros.py --por-padrao    # detalha o acerto por padrão
python comparacao_parametros.py --completo --execucoes 20   # estudo completo
```

Para cada valor de cada parâmetro, executa o AG várias vezes e reporta a **taxa
de acerto** (execuções que alcançaram o ótimo global), a **similaridade média**
e o **tempo médio por execução**. As sementes são fixas e compartilhadas entre
os pontos (números aleatórios comuns), de modo que as diferenças observadas vêm
do parâmetro variado, não da sorte.

---

## Resultados — AG × busca exaustiva

Em todos os padrões testados, o AG alcançou o mesmo resultado da busca exaustiva
(o ótimo global):

| Categoria | Padrão buscado | Similaridade |
|---|---|---|
| Letras | homem calado e metido consigo | 100,00% |
| Número | o ano era de 1857 | 100,00% |
| Pontuação | Dom Casmurro; a casa é a mesma da Renânia | 100,00% |
| Acentuação | revelação da consciência a si própria | 100,00% |
| Ruído (erros) | fechei os olhus tres ou quatro vezes | 94,44% |
| Enunciado | A casa em que moro é própria | 100,00% |

No caso com ruído, "fechei os olhus tres ou quatro vezes" foi corretamente
associado ao trecho original "fechei os olhos três ou quatro vezes".

---

## Parâmetros e justificativa empírica

Valores adotados: **população = 200**, **gerações = 130**, **taxa de mutação =
0,30**. As tabelas abaixo (15 execuções por ponto, 3 padrões) mostram *por que*
esses valores — produzidas por `comparacao_parametros.py`.

**Taxa de mutação** — taxas baixas convergem cedo demais para ótimos locais; a
partir de ~0,2–0,3 o acerto estabiliza, e taxas mais altas só encarecem o tempo
(mais saltos globais → menos reaproveitamento de cache de aptidão):

| mutação | acerto | tempo/exec |
|---:|---:|---:|
| 0,00 | 4% | 0,65 s |
| 0,05 | 44% | 0,78 s |
| 0,10 | 64% | 0,91 s |
| 0,20 | 82% | 1,18 s |
| **0,30** | **84%** | **1,46 s** |
| 0,50 | 93% | 2,25 s |
| 0,80 | 93% | 3,59 s |

**Número de gerações** — sobe rápido e estabiliza; 130 fica logo após a subida
íngreme, com margem de segurança e tempo baixo:

| gerações | acerto | tempo/exec |
|---:|---:|---:|
| 10 | 9% | 0,22 s |
| 30 | 47% | 0,46 s |
| 50 | 67% | 0,67 s |
| 80 | 80% | 0,97 s |
| **130** | **84%** | **1,46 s** |
| 200 | 96% | 2,13 s |

**Tamanho da população** — acima de ~100 o ganho médio é marginal, mas os
**padrões curtos** (bacia de atração estreita) continuam exigindo população
maior. Acerto por padrão (`--por-padrao`):

| população | Enunciado | Número (curto) | Ruído |
|---:|---:|---:|---:|
| 50 | 45% | 50% | 30% |
| 100 | 95% | 60% | 90% |
| 150 | 90% | 85% | 90% |
| **200** | **85%** | **80%** | **100%** |
| 300 | 95% | 90% | 100% |

O padrão curto "o ano era de 1857" é o gargalo — exatamente o que justifica uma
população de 200, conforme descrito no relatório.

> As tabelas reportam a taxa de acerto de **uma** execução, que é o que revela o
> gradiente. Como cada padrão é testado em 3 execuções (melhor resultado), a
> probabilidade de sucesso na prática supera 99,9%.

---

## Referências

- HOLLAND, J. H. *Adaptation in Natural and Artificial Systems.* 1975.
- GOLDBERG, D. E. *Genetic Algorithms in Search, Optimization, and Machine Learning.* 1989.
- LEVENSHTEIN, V. I. *Binary codes capable of correcting deletions, insertions, and reversals.* 1966.
- ASSIS, Machado de. *Dom Casmurro.* Rio de Janeiro: Garnier, 1899.
