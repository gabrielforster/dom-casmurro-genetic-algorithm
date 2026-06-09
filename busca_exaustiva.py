"""Busca exaustiva (força bruta) para o casamento aproximado de padrões.

Avalia TODAS as posições e TODOS os comprimentos possíveis dentro da mesma
janela em que o algoritmo genético opera (±JANELA em torno do tamanho do
padrão) e devolve o trecho de maior similaridade. Esse trecho é o **ótimo
global verdadeiro** do espaço de busca: serve de gabarito para verificar a
correção do AG (`casamento_padroes.py`).

Uso (idêntico ao do AG):

    python busca_exaustiva.py dom_casmurro.txt A casa em que moro é própria

Por que a janela ±JANELA cobre o ótimo global: a similaridade de um trecho de
comprimento C contra um padrão de comprimento P é, no melhor caso,
min(C, P) / max(C, P) — pois |C - P| edições (inserções/deleções) são
inevitáveis. Quando |C - P| > JANELA, esse teto cai muito abaixo dos padrões
de interesse, de modo que ampliar a janela não muda o ótimo encontrado. Ainda
assim, a janela é configurável (--janela) para quem quiser conferir.

Desempenho: uma distância de Levenshtein por candidato seria lenta (~10^5
candidatos). Usa-se uma versão com teto (`distancia_levenshtein_limitada`):
como só interessam trechos capazes de superar o melhor já encontrado, a
distância só precisa ser calculada até o limite que ainda permitiria melhorar.
O resultado é idêntico ao da avaliação completa — apenas descartam-se, sem
custo, candidatos comprovadamente piores.
"""

import math
import sys
import time
from collections import namedtuple

from casamento_padroes import JANELA, carregar_texto, distancia_levenshtein

Resultado = namedtuple(
    "Resultado",
    ["trecho", "similaridade", "inicio", "comprimento", "candidatos", "avaliacoes"],
)


def distancia_levenshtein_limitada(a, b, teto):
    """Distância de Levenshtein com teto (faixa diagonal de Ukkonen).

    Retorna a distância exata quando ela é <= ``teto``; caso contrário retorna
    ``teto + 1`` (basta saber que excede o limite). Computa apenas as células
    da faixa |i - j| <= teto e interrompe a linha cujo menor valor já passou do
    teto, o que torna o cálculo barato quando o teto é pequeno.
    """
    n, m = len(a), len(b)
    if teto < 0 or abs(n - m) > teto:
        return teto + 1
    infinito = teto + 1
    anterior = list(range(m + 1))
    for i in range(1, n + 1):
        atual = [infinito] * (m + 1)
        atual[0] = i if i <= teto else infinito
        inferior = max(1, i - teto)
        superior = min(m, i + teto)
        menor_da_linha = atual[0]
        ca = a[i - 1]
        for j in range(inferior, superior + 1):
            custo = 0 if ca == b[j - 1] else 1
            valor = anterior[j - 1] + custo
            por_cima = anterior[j] + 1
            if por_cima < valor:
                valor = por_cima
            por_lado = atual[j - 1] + 1
            if por_lado < valor:
                valor = por_lado
            atual[j] = valor
            if valor < menor_da_linha:
                menor_da_linha = valor
        if menor_da_linha > teto:
            return teto + 1
        anterior = atual
    return anterior[m] if anterior[m] <= teto else teto + 1


def busca_exaustiva(texto, padrao, janela=JANELA):
    """Varre todos os recortes (inicio, comprimento) e devolve o melhor.

    Retorna um ``Resultado`` com o trecho ótimo, sua similaridade em [0, 1], a
    posição/comprimento que o gerou, o número de candidatos do espaço de busca
    e quantas distâncias foram de fato calculadas (as demais foram descartadas
    pelo teto, sem alterar o resultado).
    """
    tam_texto = len(texto)
    tam_padrao = len(padrao)
    minimo = max(1, tam_padrao - janela)
    maximo = tam_padrao + janela

    melhor_sim = -1.0
    melhor_inicio = 0
    melhor_comprimento = minimo
    candidatos = 0
    avaliacoes = 0

    for comprimento in range(minimo, maximo + 1):
        normalizador = max(comprimento, tam_padrao)
        ultimo_inicio = tam_texto - comprimento
        for inicio in range(0, ultimo_inicio + 1):
            candidatos += 1
            # Para superar o melhor atual, a distância precisa ser < (1 - melhor_sim) * normalizador.
            teto = int(math.floor((1 - melhor_sim) * normalizador - 1e-9))
            if teto < 0:
                continue
            avaliacoes += 1
            trecho = texto[inicio:inicio + comprimento]
            distancia = distancia_levenshtein_limitada(trecho, padrao, teto)
            if distancia > teto:
                continue
            similaridade = 1 - distancia / normalizador
            if similaridade > melhor_sim:
                melhor_sim = similaridade
                melhor_inicio = inicio
                melhor_comprimento = comprimento

    trecho = texto[melhor_inicio:melhor_inicio + melhor_comprimento]
    return Resultado(trecho, melhor_sim, melhor_inicio, melhor_comprimento, candidatos, avaliacoes)


def main(argumentos):
    """Lê argumentos, executa a busca exaustiva e imprime o resultado."""
    if len(argumentos) < 2:
        print("Uso: python busca_exaustiva.py <arquivo> <padrão ...>")
        return
    caminho = argumentos[0]
    padrao = " ".join(argumentos[1:])
    texto = carregar_texto(caminho)

    inicio = time.perf_counter()
    resultado = busca_exaustiva(texto, padrao)
    duracao = time.perf_counter() - inicio

    porcentagem = f"{resultado.similaridade * 100:.2f}".replace(".", ",")
    print(f"Padrão buscado: {padrao}")
    print(f"Melhor indivíduo encontrado: {resultado.trecho}")
    print(f"Porcentagem de similaridade: {porcentagem}%")
    print(
        f"(ótimo global por força bruta: {resultado.candidatos:,} candidatos avaliados "
        f"em {duracao:.2f}s)".replace(",", ".")
    )


if __name__ == "__main__":
    main(sys.argv[1:])
