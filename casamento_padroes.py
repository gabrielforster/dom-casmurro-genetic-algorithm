"""Casamento aproximado de padrões em texto usando Algoritmo Genético.

Encontra, dentro de um texto grande, o trecho mais semelhante a um padrão
informado, tolerando substituições, inserções e deleções de caracteres.

Uso (o primeiro argumento é o arquivo; os demais formam o padrão):

    python casamento_padroes.py dom_casmurro.txt A casa em que moro é própria

No JDoodle: enviar o arquivo dom_casmurro.txt e colocar no campo
"Command Line Arguments" o nome do arquivo seguido do padrão.

Resumo do algoritmo genético (parâmetros em MAIÚSCULAS abaixo):
    - Tamanho da população (POPULACAO): 200 indivíduos.
    - Número de gerações (GERACOES): 130.
    - Taxa de mutação (TAXA_MUTACAO): 0.30, aplicada gene a gene.
    - Fitness: similaridade = 1 - distância de Levenshtein / maior comprimento.
    - População inicial: posições e comprimentos sorteados uniformemente.
    - Seleção: torneio de tamanho TORNEIO (k = 3).
    - Crossover: de um ponto sobre o cromossomo (início, comprimento).
    - Mutação: salto global ou deslocamento local do início e ajuste do
      comprimento dentro de uma janela JANELA em torno do tamanho do padrão.
    - Elitismo (ELITISMO) e imigrantes aleatórios (IMIGRANTES) mantêm,
      respectivamente, as melhores soluções e a diversidade da população.
    - Critério de parada: número fixo de gerações (GERACOES).

Cromossomo: par (inicio, comprimento) que recorta um trecho do texto. O
comprimento variável permite que o trecho cresça ou encolha para acomodar
inserções e deleções em relação ao padrão.
"""

import random
import re
import sys

POPULACAO = 200
GERACOES = 130
TAXA_MUTACAO = 0.30
TORNEIO = 3
ELITISMO = 5
IMIGRANTES = 25
JANELA = 8
PROB_SALTO_GLOBAL = 0.60


def carregar_texto(caminho):
    """Lê o arquivo, junta hifenizações de fim de linha e normaliza espaços."""
    with open(caminho, encoding="utf-8") as arquivo:
        bruto = arquivo.read()
    bruto = bruto.replace("-\n", "")
    return re.sub(r"\s+", " ", bruto).strip()


def distancia_levenshtein(a, b):
    """Retorna o número mínimo de edições (inserção, deleção, substituição)."""
    if len(a) < len(b):
        a, b = b, a
    anterior = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        atual = [i]
        for j, cb in enumerate(b, start=1):
            insercao = anterior[j] + 1
            delecao = atual[j - 1] + 1
            substituicao = anterior[j - 1] + (ca != cb)
            atual.append(min(insercao, delecao, substituicao))
        anterior = atual
    return anterior[-1]


def criar_fitness(texto, padrao):
    """Cria a função de aptidão para um texto e padrão, com cache de resultados."""
    tam_padrao = len(padrao)
    cache = {}

    def fitness(individuo):
        """Similaridade em [0, 1] entre o trecho do indivíduo e o padrão."""
        if individuo in cache:
            return cache[individuo]
        inicio, comprimento = individuo
        trecho = texto[inicio:inicio + comprimento]
        distancia = distancia_levenshtein(trecho, padrao)
        valor = 1 - distancia / max(len(trecho), tam_padrao)
        cache[individuo] = valor
        return valor

    return fitness


def individuo_aleatorio(tam_texto, tam_padrao):
    """Sorteia um cromossomo (inicio, comprimento) válido dentro do texto."""
    minimo = max(1, tam_padrao - JANELA)
    maximo = tam_padrao + JANELA
    comprimento = random.randint(minimo, maximo)
    inicio = random.randint(0, max(0, tam_texto - comprimento))
    return (inicio, comprimento)


def selecao_torneio(populacao, fitness):
    """Seleciona um indivíduo: o mais apto entre TORNEIO sorteados."""
    competidores = random.sample(populacao, TORNEIO)
    return max(competidores, key=fitness)


def crossover(pai, mae):
    """Crossover de um ponto: os filhos trocam o gene de comprimento."""
    filho1 = (pai[0], mae[1])
    filho2 = (mae[0], pai[1])
    return filho1, filho2


def mutacao(individuo, tam_texto, tam_padrao):
    """Muta o início (salto global ou deslocamento local) e o comprimento."""
    inicio, comprimento = individuo
    minimo = max(1, tam_padrao - JANELA)
    maximo = tam_padrao + JANELA
    if random.random() < TAXA_MUTACAO:
        if random.random() < PROB_SALTO_GLOBAL:
            inicio = random.randint(0, max(0, tam_texto - 1))
        else:
            inicio += random.randint(-tam_padrao, tam_padrao)
    if random.random() < TAXA_MUTACAO:
        comprimento += random.randint(-2, 2)
    comprimento = min(max(comprimento, minimo), maximo)
    inicio = min(max(inicio, 0), max(0, tam_texto - comprimento))
    return (inicio, comprimento)


def algoritmo_genetico(texto, padrao):
    """Executa o algoritmo genético e retorna (melhor_trecho, similaridade)."""
    tam_texto = len(texto)
    tam_padrao = len(padrao)
    fitness = criar_fitness(texto, padrao)

    populacao = [individuo_aleatorio(tam_texto, tam_padrao) for _ in range(POPULACAO)]
    melhor = max(populacao, key=fitness)

    for _ in range(GERACOES):
        populacao.sort(key=fitness, reverse=True)
        if fitness(populacao[0]) > fitness(melhor):
            melhor = populacao[0]

        proxima = populacao[:ELITISMO]
        proxima += [individuo_aleatorio(tam_texto, tam_padrao) for _ in range(IMIGRANTES)]

        while len(proxima) < POPULACAO:
            pai = selecao_torneio(populacao, fitness)
            mae = selecao_torneio(populacao, fitness)
            for filho in crossover(pai, mae):
                proxima.append(mutacao(filho, tam_texto, tam_padrao))
                if len(proxima) >= POPULACAO:
                    break
        populacao = proxima

    candidato = max(populacao, key=fitness)
    if fitness(candidato) > fitness(melhor):
        melhor = candidato

    inicio, comprimento = melhor
    return texto[inicio:inicio + comprimento], fitness(melhor)


def main(argumentos):
    """Lê argumentos, executa a busca e imprime o resultado."""
    if len(argumentos) < 2:
        print("Uso: python casamento_padroes.py <arquivo> <padrão ...>")
        return
    caminho = argumentos[0]
    padrao = " ".join(argumentos[1:])
    texto = carregar_texto(caminho)
    trecho, similaridade = algoritmo_genetico(texto, padrao)

    porcentagem = f"{similaridade * 100:.2f}".replace(".", ",")
    print(f"Padrão buscado: {padrao}")
    print(f"Melhor indivíduo encontrado: {trecho}")
    print(f"Porcentagem de similaridade: {porcentagem}%")


if __name__ == "__main__":
    main(sys.argv[1:])
