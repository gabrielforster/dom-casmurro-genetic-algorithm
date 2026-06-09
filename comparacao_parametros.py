"""Comparação de parâmetros do AG: por que 200 / 130 / 0,30?

Mede, de forma reprodutível, o efeito de cada parâmetro na qualidade da busca,
usando como gabarito o ótimo global obtido pela busca exaustiva
(`busca_exaustiva.py`). É o experimento que justifica os valores escolhidos no
relatório e na apresentação:

    - Tamanho da população .... POPULACAO = 200
    - Número de gerações ....... GERACOES  = 130
    - Taxa de mutação .......... TAXA_MUTACAO = 0,30

Para cada ponto de cada varredura, executa o AG várias vezes e reporta:

    - taxa de acerto ......... % de execuções que alcançaram o ótimo global
    - similaridade média ..... média da similaridade do melhor indivíduo
    - tempo médio ............ segundos por execução

Como cada execução usa uma semente fixa compartilhada entre todos os pontos
(números aleatórios comuns), as diferenças observadas vêm do parâmetro variado,
não da sorte. O AG executado é exatamente o de `casamento_padroes.py`: as
constantes do módulo são temporariamente substituídas e restauradas ao final.

Uso:

    python comparacao_parametros.py                 # varreduras padrão
    python comparacao_parametros.py --execucoes 20  # mais execuções por ponto
    python comparacao_parametros.py --por-padrao    # detalhar o acerto por padrão
    python comparacao_parametros.py --completo      # todos os padrões do relatório
    python comparacao_parametros.py --sem-csv       # não gravar arquivos .csv

Os resultados são impressos como tabelas (prontas para a apresentação) e
gravados em comparacao_populacao.csv, comparacao_geracoes.csv e
comparacao_mutacao.csv (salvo --sem-csv).
"""

import argparse
import csv
import random
import time

import casamento_padroes as cp
from busca_exaustiva import busca_exaustiva

# Valores usados em produção (capturados antes de qualquer substituição).
POPULACAO_PADRAO = cp.POPULACAO
GERACOES_PADRAO = cp.GERACOES
MUTACAO_PADRAO = cp.TAXA_MUTACAO

ARQUIVO = "dom_casmurro.txt"
SEMENTE_BASE = 20240617  # base fixa: torna o experimento reprodutível

# Padrões de teste rotulados (subconjunto + conjunto completo do relatório).
# O "enunciado" tem uma armadilha conhecida ("a casa em que me criei"), ótimo
# para evidenciar convergência prematura com mutação baixa.
PADROES_PADRAO = [
    ("Enunciado", "A casa em que moro é própria"),
    ("Número", "o ano era de 1857"),
    ("Ruído", "fechei os olhus tres ou quatro vezes"),
]
PADROES_EXTRA = [
    ("Letras", "homem calado e metido consigo"),
    ("Pontuação", "Dom Casmurro; a casa é a mesma da Renânia"),
    ("Acentuação", "revelação da consciência a si própria"),
]

# Pontos de cada varredura. O valor de produção aparece em cada grade.
GRADE_POPULACAO = [25, 50, 100, 150, 200, 300, 400]
GRADE_GERACOES = [10, 30, 50, 80, 130, 200]
GRADE_MUTACAO = [0.0, 0.05, 0.10, 0.20, 0.30, 0.50, 0.80]

TOLERANCIA = 1e-6  # acerto = similaridade >= ótimo global (a menos de erro de ponto flutuante)


def executar_ga(texto, padrao, populacao, geracoes, mutacao, semente):
    """Roda o AG de casamento_padroes com parâmetros e semente dados.

    Substitui temporariamente as constantes do módulo e as restaura ao final,
    garantindo que o algoritmo executado é idêntico ao de produção.
    """
    pop, ger, mut = cp.POPULACAO, cp.GERACOES, cp.TAXA_MUTACAO
    try:
        cp.POPULACAO, cp.GERACOES, cp.TAXA_MUTACAO = populacao, geracoes, mutacao
        random.seed(semente)
        inicio = time.perf_counter()
        _, similaridade = cp.algoritmo_genetico(texto, padrao)
        duracao = time.perf_counter() - inicio
    finally:
        cp.POPULACAO, cp.GERACOES, cp.TAXA_MUTACAO = pop, ger, mut
    return similaridade, duracao


def medir_ponto(texto, padroes, otimos, populacao, geracoes, mutacao, execucoes):
    """Mede um ponto da varredura, agregando todos os padrões e execuções.

    Devolve (taxa_de_acerto, similaridade_media, tempo_medio_por_execucao).
    """
    acertos = 0
    soma_sim = 0.0
    soma_tempo = 0.0
    total = 0
    por_padrao = {}
    for indice, (rotulo, padrao) in enumerate(padroes):
        otimo = otimos[rotulo]
        acertos_padrao = 0
        for execucao in range(execucoes):
            # Mesma semente para o mesmo (padrão, execução) em todos os pontos
            # da varredura (números aleatórios comuns). Determinística entre
            # execuções do script — o índice do padrão evita colisões.
            semente = SEMENTE_BASE + indice * 1000 + execucao
            similaridade, duracao = executar_ga(
                texto, padrao, populacao, geracoes, mutacao, semente
            )
            soma_sim += similaridade
            soma_tempo += duracao
            if similaridade >= otimo - TOLERANCIA:
                acertos += 1
                acertos_padrao += 1
            total += 1
        por_padrao[rotulo] = acertos_padrao / execucoes
    return acertos / total, soma_sim / total, soma_tempo / total, por_padrao


def imprimir_tabela(titulo, subtitulo, rotulo_coluna, linhas, valor_producao):
    """Imprime uma tabela formatada; marca o valor usado em produção."""
    print()
    print(titulo)
    print(subtitulo)
    print(f"  {rotulo_coluna:>12} | {'acerto':>7} | {'similar. média':>14} | {'tempo/exec':>10}")
    print(f"  {'-' * 12}-+-{'-' * 7}-+-{'-' * 14}-+-{'-' * 10}")
    for valor, acerto, sim, tempo in linhas:
        marca = "  <- escolhido" if valor == valor_producao else ""
        print(
            f"  {valor:>12} | {acerto * 100:6.1f}% | {sim * 100:13.1f}% | {tempo:9.2f}s{marca}"
        )


def imprimir_matriz_por_padrao(rotulo_coluna, padroes, matriz, valor_producao):
    """Imprime a taxa de acerto por padrão (colunas) × valor do parâmetro (linhas).

    Revela qual padrão é o gargalo — tipicamente os curtos, cuja bacia de
    atração é estreita e que por isso exigem população/gerações maiores.
    """
    rotulos = [rotulo for rotulo, _ in padroes]
    print("  acerto por padrão:")
    cabecalho = f"  {rotulo_coluna:>12} | " + " | ".join(f"{r:>10}" for r in rotulos)
    print(cabecalho)
    print("  " + "-" * (len(cabecalho) - 2))
    for valor, por_padrao in matriz:
        marca = "  <- escolhido" if valor == valor_producao else ""
        celulas = " | ".join(f"{por_padrao[r] * 100:9.0f}%" for r in rotulos)
        print(f"  {valor:>12} | {celulas}{marca}")


def gravar_csv(caminho, rotulo_coluna, linhas):
    """Grava as linhas de uma varredura em CSV (uma linha por ponto)."""
    with open(caminho, "w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow([rotulo_coluna, "taxa_acerto", "similaridade_media", "tempo_medio_s"])
        for valor, acerto, sim, tempo in linhas:
            escritor.writerow([valor, f"{acerto:.4f}", f"{sim:.4f}", f"{tempo:.4f}"])
    print(f"  (CSV salvo em {caminho})")


def varrer(texto, padroes, otimos, grade, execucoes, parametros):
    """Executa uma varredura sobre `grade`, fixando os demais parâmetros.

    `parametros` é uma função valor -> (populacao, geracoes, mutacao).
    Devolve (linhas, matriz): linhas com (valor, acerto, sim, tempo) e a
    matriz com (valor, {rotulo: taxa_de_acerto}) por padrão.
    """
    linhas = []
    matriz = []
    for valor in grade:
        populacao, geracoes, mutacao = parametros(valor)
        acerto, sim, tempo, por_padrao = medir_ponto(
            texto, padroes, otimos, populacao, geracoes, mutacao, execucoes
        )
        linhas.append((valor, acerto, sim, tempo))
        matriz.append((valor, por_padrao))
        print(f"    ponto {valor}: acerto {acerto * 100:.0f}%", flush=True)
    return linhas, matriz


def main():
    """Lê opções, calcula os ótimos globais e roda as três varreduras."""
    analisador = argparse.ArgumentParser(description="Comparação de parâmetros do AG.")
    analisador.add_argument("--execucoes", type=int, default=10,
                            help="execuções do AG por ponto (padrão: 10)")
    analisador.add_argument("--completo", action="store_true",
                            help="usar todos os 6 padrões do relatório (mais lento)")
    analisador.add_argument("--por-padrao", action="store_true",
                            help="detalhar o acerto por padrão (mostra o gargalo)")
    analisador.add_argument("--sem-csv", action="store_true",
                            help="não gravar arquivos .csv")
    opcoes = analisador.parse_args()

    padroes = PADROES_PADRAO + (PADROES_EXTRA if opcoes.completo else [])
    texto = cp.carregar_texto(ARQUIVO)

    print("Ótimo global de cada padrão (busca exaustiva):")
    otimos = {}
    for rotulo, padrao in padroes:
        resultado = busca_exaustiva(texto, padrao)
        otimos[rotulo] = resultado.similaridade
        print(f"  {rotulo:11s} {resultado.similaridade * 100:6.2f}%  '{padrao}'")

    base = f"{len(padroes)} padrão(ões), {opcoes.execucoes} execuções/ponto"

    # 1. População (gerações e mutação fixas no valor de produção).
    linhas_pop, matriz_pop = varrer(
        texto, padroes, otimos, GRADE_POPULACAO, opcoes.execucoes,
        lambda v: (v, GERACOES_PADRAO, MUTACAO_PADRAO),
    )
    imprimir_tabela(
        "VARREDURA 1 — TAMANHO DA POPULAÇÃO",
        f"  (gerações={GERACOES_PADRAO}, mutação={MUTACAO_PADRAO}; {base})",
        "população", linhas_pop, POPULACAO_PADRAO,
    )
    if opcoes.por_padrao:
        imprimir_matriz_por_padrao("população", padroes, matriz_pop, POPULACAO_PADRAO)
    if not opcoes.sem_csv:
        gravar_csv("comparacao_populacao.csv", "populacao", linhas_pop)

    # 2. Gerações (população e mutação fixas no valor de produção).
    linhas_ger, matriz_ger = varrer(
        texto, padroes, otimos, GRADE_GERACOES, opcoes.execucoes,
        lambda v: (POPULACAO_PADRAO, v, MUTACAO_PADRAO),
    )
    imprimir_tabela(
        "VARREDURA 2 — NÚMERO DE GERAÇÕES",
        f"  (população={POPULACAO_PADRAO}, mutação={MUTACAO_PADRAO}; {base})",
        "gerações", linhas_ger, GERACOES_PADRAO,
    )
    if opcoes.por_padrao:
        imprimir_matriz_por_padrao("gerações", padroes, matriz_ger, GERACOES_PADRAO)
    if not opcoes.sem_csv:
        gravar_csv("comparacao_geracoes.csv", "geracoes", linhas_ger)

    # 3. Taxa de mutação (população e gerações fixas no valor de produção).
    linhas_mut, matriz_mut = varrer(
        texto, padroes, otimos, GRADE_MUTACAO, opcoes.execucoes,
        lambda v: (POPULACAO_PADRAO, GERACOES_PADRAO, v),
    )
    imprimir_tabela(
        "VARREDURA 3 — TAXA DE MUTAÇÃO",
        f"  (população={POPULACAO_PADRAO}, gerações={GERACOES_PADRAO}; {base})",
        "mutação", linhas_mut, MUTACAO_PADRAO,
    )
    if opcoes.por_padrao:
        imprimir_matriz_por_padrao("mutação", padroes, matriz_mut, MUTACAO_PADRAO)
    if not opcoes.sem_csv:
        gravar_csv("comparacao_mutacao.csv", "mutacao", linhas_mut)

    print()
    print("Leitura: a taxa de acerto sobe com população, gerações e mutação até")
    print(f"estabilizar; {POPULACAO_PADRAO}/{GERACOES_PADRAO}/{MUTACAO_PADRAO} são os menores valores que")
    print("conciliam acerto ~100% e tempo de execução baixo — valores maiores")
    print("custam mais sem ganho prático; menores derrubam o acerto.")


if __name__ == "__main__":
    main()
